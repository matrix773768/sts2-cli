"""Paired BV64 initialization, fixed inventory learning, and development selection."""
from argparse import ArgumentParser
from datetime import datetime
from math import floor
import os
from time import perf_counter, sleep, time

import numpy as np
import torch

from bs_paths import BV, HERE, OUT, POLICY, WEIGHTS, deadline, open_pin, pin, read, save, sha
from bs_data import MIX, POPULATIONS, Pack, Sampler, panel, train_rows
from bs_model import losses, model

PAIR = ("BV64-DATA", "BV64-PROGRESS")
SEED = 120920263
BATCH = 128
INTERVAL = 2048


def init():
    assert torch.cuda.is_available()
    torch.set_num_threads(1)
    torch.manual_seed(SEED)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    best = read(BV / "model-sealed.json")
    assert best["best"] == 3072 and best["policy"] == sha(POLICY)
    prior = torch.load(open_pin(best["weights"]), map_location="cpu", weights_only=True)
    assert prior["step"] == best["best"]
    return prior["state"]


def optimizer(net):
    return torch.optim.AdamW(net.parameters(), lr=.00035, weight_decay=.01, foreach=True)


def step(nets, opts, inputs):
    build, query, targets = inputs
    norms = {}
    for arm, net in nets.items():
        opt = opts[arm]
        opt.zero_grad(set_to_none=True)
        loss = losses(net(build,query),targets)[0]
        loss.backward()
        norms[arm] = torch.nn.utils.clip_grad_norm_(net.parameters(),2.,foreach=True).detach()
        opt.step()
    return norms


def compact(pred, labels):
    dead, h, y, target, available = labels.T
    p = pred[:,0]
    remaining = dead == 0
    d = np.logaddexp(0,p)-dead*p
    ell = pred[:,1]-(h-y)/20
    prob = 1/(1+np.exp(-np.clip(p,-40,40)))
    output = dict(death_BCE=float(d.mean()), survive_MSE=float((ell[remaining]**2).mean()),
                  terminal_RMSE=float(np.sqrt(np.mean(((1-prob)*(h-20*pred[:,1])-y)**2))),
                  alive=int(remaining.sum()), n=len(labels))
    output["shared_loss"] = output["death_BCE"]+output["survive_MSE"]
    if pred.shape[-1]==3:
        known = available.astype(bool)
        value = 1/(1+np.exp(-np.clip(pred[:,2],-40,40)))
        output.update(progress_MSE=float(((value[known]-target[known])**2).mean()), progress_n=int(known.sum()))
    assert all(np.isfinite(v) for v in output.values())
    return output


@torch.inference_mode()
def measure(net, data, ids):
    predictions, labels = [], []
    net.eval()
    for ix in ids.split(512):
        b,q,_=data.batch(ix)
        predictions.append(net(b,q).cpu().numpy())
        labels.append(data.expected[ix].cpu().numpy())
    return compact(np.concatenate(predictions),np.concatenate(labels))


def write_checkpoint(path, payload):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp = path.with_suffix(".writing")
    torch.save(payload,temp)
    os.replace(temp,path)


def benchmark(pack,state,updates):
    sampler=Sampler(pack,SEED+55)
    phases={}
    for label,names in (("matched",PAIR),("progress",PAIR[1:])):
        arm={k:model(k,state,"cuda") for k in names}
        opts={k:optimizer(net) for k,net in arm.items()}
        for _ in range(32):
            step(arm,opts,pack.batch(torch.as_tensor(sampler.take(BATCH),device="cuda")))
        torch.cuda.synchronize()
        start=perf_counter()
        for _ in range(updates):
            step(arm,opts,pack.batch(torch.as_tensor(sampler.take(BATCH),device="cuda")))
        torch.cuda.synchronize()
        phases[label]=dict(steps=updates,seconds=perf_counter()-start)
        phases[label]["steps_per_s"]=updates/phases[label]["seconds"]
    return phases


def probe():
    begin=perf_counter()
    state=init()
    pack=Pack(train_rows(probe=True),"cuda")
    sampler=Sampler(pack,SEED+1)
    both={a:model(a,state,"cuda") for a in PAIR}
    ids=torch.as_tensor(sampler.take(BATCH),device="cuda")
    b,q,_=pack.batch(ids)
    with torch.inference_mode():
        a=both[PAIR[0]](b,q)
        c=both[PAIR[1]](b,q)[:,:2]
        assert torch.equal(a,c) or torch.max(torch.abs(a-c)).item()<1.e-6
    phases=benchmark(pack,state,256)
    save(OUT/"training-probe.json",dict(phases=phases,probe=pack.stats,inherited_scores_match=True,
                                      peak_cuda_mb=torch.cuda.max_memory_allocated()/2**20,wall_s=perf_counter()-begin))
    print("GPU throughput",phases,flush=True)


def define_freeze(train, state, setup):
    old_pace=read(OUT/"training-probe.json")["phases"]
    pace=benchmark(train,state,128) if time()+480<deadline("fitting") else old_pace
    torch.manual_seed(SEED)
    minutes_left=deadline("fitting")-time()-210
    can_match=floor(minutes_left*pace["matched"]["steps_per_s"]*.74/INTERVAL)*INTERVAL
    arms=PAIR if can_match>=16384 else PAIR[1:]
    rate=pace["matched" if arms==PAIR else "progress"]["steps_per_s"]
    possible=max(INTERVAL,floor(minutes_left*rate*.74/INTERVAL)*INTERVAL)
    useful=max(32768, int(np.ceil(train.rows*20/BATCH/INTERVAL))*INTERVAL)
    doses=min(possible,useful,65536)
    freeze=dict(arms=list(arms),updates=doses,probe_rates=pace, initial_probe=old_pace,fp32=True,batch=BATCH,lr=.00035,wd=.01,clip=2.,
        every=INTERVAL,seed=SEED, population_names=list(POPULATIONS),mix=list(MIX),setup_s=setup,
        sampler="population then equal source world, then label",minimum_updates=min(16384,doses),plateau=12288,
        select="earliest minimum shared death BCE + normalized survival MSE on dev",
        independent_checkpoints_before_confirmation=True,policy=sha(POLICY),
        sample_sources={f:sha(OUT/f) for f in ("reuse-bv1.json","reuse-ov2.json","battle-pilot.json","production-progress.json",
                                             "supplement-progress.json","training-world-progress.json") if (OUT/f).exists()},
        panels={k:sha(OUT/f"battle-plan-{k}.json.gz") for k in ("dev","confirm","marginal","relic")
                if (OUT/f"battle-plan-{k}.json.gz").exists()},
        code={filename:sha(HERE/filename) for filename in ("bs_model.py","bs_data.py","bs_train.py")},
        train_stats=train.stats)
    save(OUT/"training-freeze.json",freeze)
    return freeze


def fit():
    from bs_ready import read_stop
    for frozen,receipt in (("supplement-freeze.json","supplement-progress.json"),
                           ("training-world-freeze.json","training-world-progress.json")):
        if not (OUT/frozen).exists():
            continue
        while read_stop(OUT/receipt) in ("pending","running"):
            if time()+300>=deadline("fitting"):
                raise TimeoutError(f"The supplemental inventory {receipt} has not reached its cutoff")
            sleep(5)
    stamp=datetime.now().astimezone().isoformat(); began=perf_counter()
    state=init()
    train=Pack(train_rows(),"cuda")
    dev=panel("dev","cuda")
    device="cuda"
    path=OUT/"training-freeze.json"
    freeze=read(path) if path.exists() else define_freeze(train,state,perf_counter()-began)
    assert freeze["train_stats"]==train.stats
    assert all(sha(OUT/name)==expected for name,expected in freeze["sample_sources"].items())
    token=sha(path)
    nets={a:model(a,state,device) for a in freeze["arms"]}
    opts={a:optimizer(net) for a,net in nets.items()}
    sampler=Sampler(train,SEED+1)
    train_probe=torch.as_tensor(sampler.take(6144),device=device)
    dev_ids=torch.arange(dev.rows,device=device)
    latest=0; hist=[]; best={}; plateau={a:[0,1.e6] for a in nets}
    recent=OUT/"training-progress.json"
    if recent.exists():
        prev=read(recent)
        latest=prev["latest"]; hist=prev["history"]; best=prev["best"]; plateau=prev["plateau"]
        ck=torch.load(WEIGHTS/f"step-{latest:05d}.pt",map_location=device,weights_only=True)
        assert ck["freeze"]==token
        sampler.rng.bit_generator.state=ck["sampler"]
        torch.set_rng_state(ck["torch"].cpu()); torch.cuda.set_rng_state(ck["cuda"].cpu())
        for arm in nets:
            nets[arm].load_state_dict(ck["weights"][arm],strict=True)
            opts[arm].load_state_dict(ck["optimizer"][arm])
    else:
        hist.append(dict(step=0,dev={a:measure(net,dev,dev_ids) for a,net in nets.items()},
                         train={a:measure(net,train,train_probe) for a,net in nets.items()}))
    stop="frozen_updates"
    for end in range(latest+INTERVAL, freeze["updates"]+1, INTERVAL):
        if latest and time()+INTERVAL/pace(last=hist[-1],arms=freeze["arms"]) + 120 >= deadline("fitting"):
            stop="training_time_line"
            break
        norms={a:[] for a in nets}
        for net in nets.values():
            net.train()
        if latest>=freeze["updates"]*2//3:
            for opt in opts.values():
                opt.param_groups[0]["lr"]=.0001
        tick=perf_counter()
        for _ in range(INTERVAL):
            ix=torch.as_tensor(sampler.take(BATCH),device=device)
            result=step(nets,opts,train.batch(ix))
            for a,g in result.items():
                norms[a].append(g)
        norm={a:torch.stack(q).cpu() for a,q in norms.items()}
        assert all(torch.isfinite(q).all() for q in norm.values()), f"Nonfinite gradient by {end}"
        seconds=perf_counter()-tick
        row=dict(step=end,seconds=seconds,updates_s=INTERVAL/seconds,
                 gradient={a:dict(mean=float(q.mean()),maximum=float(q.max()),clip_rate=float((q>2).float().mean())) for a,q in norm.items()},
                 dev={a:measure(net,dev,dev_ids) for a,net in nets.items()},
                 train={a:measure(net,train,train_probe) for a,net in nets.items()})
        hist.append(row)
        for a,net in nets.items():
            score=row["dev"][a]["shared_loss"]
            if a not in best or score<best[a]["value"]:
                checkpoint=WEIGHTS/f"best-{a}-{end:05d}.pt"
                write_checkpoint(checkpoint,dict(step=end,role=a,weights=net.state_dict(),freeze=token))
                best[a]=dict(step=end,value=score,file=pin(checkpoint))
            if score<=plateau[a][1]-.002:
                plateau[a]=[end,score]
        latest=end
        ckpath=WEIGHTS/f"step-{latest:05d}.pt"
        write_checkpoint(ckpath,dict(step=latest,freeze=token,weights={a:v.state_dict() for a,v in nets.items()},
            optimizer={a:v.state_dict() for a,v in opts.items()},sampler=sampler.rng.bit_generator.state,
            torch=torch.get_rng_state(),cuda=torch.cuda.get_rng_state()))
        save(recent,dict(latest=latest,checkpoint=pin(ckpath),history=hist,best=best,plateau=plateau,
                         setup=freeze["setup_s"],train=train.stats,dev=dev.stats,fit_wall_s=perf_counter()-began))
        print(latest,{a:round(v["shared_loss"],6) for a,v in row["dev"].items()},row["updates_s"],flush=True)
        if latest>=freeze["minimum_updates"] and all(latest-v[0]>=freeze["plateau"] for v in plateau.values()):
            stop="matched_development_plateau"
            break
    assert latest and set(best)==set(nets)
    save(OUT/"model-sealed.json",dict(best=best,latest=latest,latest_file=pin(WEIGHTS/f"step-{latest:05d}.pt"),freeze=token,
         stopped=stop,started=stamp,sealed=datetime.now().astimezone().isoformat(),panels=freeze["panels"],
         wall_s=perf_counter()-began,confirmation_read_before_seal=False))


def pace(last,arms):
    if "updates_s" in last:
        return max(1,last["updates_s"]*.80)
    return read(OUT/"training-probe.json")["phases"]["matched" if tuple(arms)==PAIR else "progress"]["steps_per_s"]*.75


if __name__=="__main__":
    cli=ArgumentParser(); cli.add_argument("--probe",action="store_true")
    probe() if cli.parse_args().probe else fit()
