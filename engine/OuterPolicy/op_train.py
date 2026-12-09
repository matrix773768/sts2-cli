"""Train the paired Direct and Growth OV64 arms on identical sampled indices."""
from copy import deepcopy
from datetime import datetime
from math import floor
from time import perf_counter,time

import torch

from op_model import OVProgress, Panel, TASKS, losses, totals
from op_paths import HERE, OUT, POLICY, WEIGHTS, deadline, open_pin, pin, read, save, sha
from ov_train import Sampler, at

ARMS=("Direct","Growth")
BATCH=128
INTERVAL=1024
SEED=2026120904
LR=.00035


def models(initial,device):
    return {name:deepcopy(initial).to(device) for name in ARMS}


def optimizers(nets):
    return {k:torch.optim.AdamW(m.parameters(),lr=LR,weight_decay=.01,foreach=True) for k,m in nets.items()}


def step(nets,optim,inputs,target):
    norms={}
    for name, net in nets.items():
        opt=optim[name]
        opt.zero_grad(set_to_none=True)
        main,aux,_=losses(*totals(net(*inputs,main_only=name=="Direct"),target))
        (main if name=="Direct" else main+aux).backward()
        norms[name]=torch.nn.utils.clip_grad_norm_(net.parameters(),2.,foreach=True).detach()
        opt.step()
    return norms


@torch.inference_mode()
def assess(nets,panel,ix):
    out={}
    for name,net in nets.items():
        net.eval()
        sums=torch.zeros(len(TASKS),device=panel.device)
        counts=torch.zeros_like(sums)
        for batch in ix.split(512):
            a,b=totals(net(*panel.inputs(batch),main_only=name=="Direct"),panel.targets(batch))
            sums+=a; counts+=b
        main,aux,terms=losses(sums,counts)
        assert torch.isfinite(terms).all()
        keys=[i for i,k in enumerate(TASKS) if name=="Growth" or i>=5]
        result=dict(main=float(main),tasks={TASKS[i]:float(terms[i]) for i in keys},counts={TASKS[i]:int(counts[i]) for i in keys})
        if name=="Growth":
            result["aux"]=float(aux)
        out[name]=result
    return out


def sampling(panel):
    sampler=Sampler(panel)
    sampler.random.manual_seed(SEED+1)
    return sampler


def benchmark(train,initial):
    nets=models(initial,train.device)
    opts=optimizers(nets)
    sampler=sampling(train)
    clock=perf_counter()
    steps=144
    for i in range(steps+16):
        if i==16:
            torch.cuda.synchronize()
            clock=perf_counter()
        indices=sampler.pick(BATCH)
        step(nets,opts,train.inputs(indices),train.targets(indices))
    torch.cuda.synchronize()
    return steps/(perf_counter()-clock)


def freeze(train,dev,initial):
    pace=benchmark(train,initial)
    available=deadline("fit_latest")-time()-300
    dose=min(32768,max(INTERVAL,floor(available*pace*.74/INTERVAL)*INTERVAL))
    assert dose>=8192,(pace,available,dose)
    lr_switch=16384 if dose>16384 else max(INTERVAL,2*(dose//INTERVAL)//3*INTERVAL)
    initial_path=WEIGHTS/"initial.pt"
    at(initial_path,dict(weights=initial.state_dict(),seed=SEED,step=0))
    return dict(arms=list(ARMS),policy=sha(POLICY),initial=pin(initial_path),initialization="same new FP32 state",
         training=sha(OUT/"labels-train.json"),development=sha(OUT/"labels-dev.json"),probe_updates_per_s=pace,
         rows=train.rows,dev_rows=dev.rows,batch=BATCH,update_limit=dose,interval=INTERVAL,seed=SEED,lr=LR,late_lr=.0001,
         lower_lr_after=lr_switch,weight_decay=.01,clip=2.,minimum=min(dose,16384),plateau=8192,threshold=.002,
         main="mean floor MSE, terminal progress MSE, real win BCE",aux="lambda 1: mean survival, resource, mean(delta p, delta W/20, Boss-only delta z)",
         sampler="one common world-uniform then visited-decision-uniform sequence",select="strict minimum development main, earliest tie",
         code={f:sha(HERE/f) for f in ("op_train.py","op_model.py","op_features.py","op_labels.py")})


def fit():
    start=perf_counter()
    stamp=datetime.now().astimezone().isoformat()
    assert torch.cuda.is_available() and not (OUT/"model-sealed.json").exists()
    torch.set_num_threads(1)
    torch.manual_seed(SEED)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    train,dev=(Panel(k,"cuda") for k in ("train","dev"))
    assert train.manifest["complete"] and dev.manifest["complete"]
    assert train.rows==442397 and dev.rows==13831
    assert train.build_dim==dev.build_dim and not set(train.data["world_id"].unique().tolist())&set(dev.data["world_id"].unique().tolist())
    initial=OVProgress(train.build_dim)
    specpath=OUT/"training-freeze.json"
    if specpath.exists():
        config=read(specpath)
        original=torch.load(open_pin(config["initial"]),weights_only=True,map_location="cpu")
        initial.load_state_dict(original["weights"],strict=True)
        assert config["training"]==sha(OUT/"labels-train.json") and config["development"]==sha(OUT/"labels-dev.json")
    else:
        config=freeze(train,dev,initial)
        save(specpath,config)
    stamp_sha=sha(specpath)
    nets=models(initial,"cuda")
    assert all(torch.equal(a,b) for a,b in zip(nets[ARMS[0]].parameters(),nets[ARMS[1]].parameters(),strict=True))
    opts=optimizers(nets)
    sampler=sampling(train)
    train_probe=sampler.pick(6144)
    dev_ix=torch.arange(dev.rows,device=dev.device)
    latest=0
    history=[]
    best={}
    stable={k:(0,10.) for k in ARMS}
    journal=OUT/"training-progress.json"
    if journal.exists():
        previous=read(journal)
        history,best,stable,latest=(previous[k] for k in ("history","best","stable","latest"))
        state=torch.load(open_pin(previous["checkpoint"]),weights_only=True,map_location="cpu")
        assert state["freeze"]==stamp_sha and state["step"]==latest
        for name in ARMS:
            nets[name].load_state_dict(state["weights"][name])
            opts[name].load_state_dict(state["optimizers"][name])
        sampler.random.set_state(state["sampler"])
        torch.set_rng_state(state["torch"])
        torch.cuda.set_rng_state(state["cuda"])
    else:
        history.append(dict(step=0,train=assess(nets,train,train_probe),dev=assess(nets,dev,dev_ix)))
    stop="frozen_updates"
    setup_s=perf_counter()-start
    for end in range(latest+INTERVAL,config["update_limit"]+1,INTERVAL):
        pace=history[-1].get("updates_s",config["probe_updates_per_s"])
        if time()+INTERVAL/max(1,pace*.8)+60>=deadline("fit_latest") and latest:
            stop="fit_time_line"
            break
        tick=perf_counter()
        for a in ARMS:
            nets[a].train()
            opts[a].param_groups[0]["lr"]=LR if latest<config["lower_lr_after"] else config["late_lr"]
        norms={a:[] for a in ARMS}
        sample_witness=[]
        for i in range(INTERVAL):
            ix=sampler.pick(BATCH)
            if i in (0,INTERVAL-1):
                sample_witness.append(ix.cpu().tolist())
            for a,g in step(nets,opts,train.inputs(ix),train.targets(ix)).items():
                norms[a].append(g)
        norms={a:torch.stack(v).cpu() for a,v in norms.items()}
        assert all(torch.isfinite(x).all() for x in norms.values()),end
        seconds=perf_counter()-tick
        report=dict(step=end,seconds=seconds,updates_s=INTERVAL/seconds,train=assess(nets,train,train_probe),
            dev=assess(nets,dev,dev_ix),sample_witness=sample_witness,
            gradient={a:dict(mean=float(v.mean()),maximum=float(v.max()),clipped=float((v>2).float().mean())) for a,v in norms.items()})
        history.append(report)
        for name, net in nets.items():
            score=report["dev"][name]["main"]
            if name not in best or score<best[name]["dev_main"]:
                path=WEIGHTS/f"best-{name}-{end:05}.pt"
                at(path,dict(step=end,weights=net.state_dict(),freeze=stamp_sha))
                best[name]=dict(step=end,dev_main=score,file=pin(path))
            if score<stable[name][1]-config["threshold"]:
                stable[name]=(end,score)
        latest=end
        path=WEIGHTS/f"step-{latest:05}.pt"
        at(path,dict(step=latest,freeze=stamp_sha,weights={a:v.state_dict() for a,v in nets.items()},
                     optimizers={a:v.state_dict() for a,v in opts.items()},sampler=sampler.random.get_state(),
                     torch=torch.get_rng_state(),cuda=torch.cuda.get_rng_state()))
        save(journal,dict(latest=latest,best=best,stable=stable,history=history,checkpoint=pin(path),
                          setup_s=setup_s,wall_s=perf_counter()-start))
        print(end,{a:round(report["dev"][a]["main"],6) for a in ARMS},round(report["updates_s"],2),flush=True)
        if latest>=config["minimum"] and all(latest-v[0]>=config["plateau"] for v in stable.values()):
            stop="matched_development_plateau"
            break
    assert latest and set(best)==set(ARMS)
    save(OUT/"model-sealed.json",dict(policy=sha(POLICY),freeze=stamp_sha,best=best,latest=latest,
         latest_file=pin(WEIGHTS/f"step-{latest:05}.pt"),stop=stop,started=stamp,sealed=datetime.now().astimezone().isoformat(),
         wall_s=perf_counter()-start,peak_cuda_mb=torch.cuda.max_memory_allocated()/2**20,confirmation_open=False))


if __name__=="__main__":
    fit()
