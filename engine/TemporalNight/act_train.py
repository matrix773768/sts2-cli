"""Act-I backend migration and online learning of the B-XL card-reward value."""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
import random
from statistics import mean
from time import perf_counter, sleep, time

import numpy as np
import torch
from torch.nn import functional as F

from act_native import ActWorkers, PILOT_RANGE, WORLDS, card_family, freeze_worlds, p, run_shards, source_pins
from night_paths import CONTRACT, OUT, RAW, arm_directory, cutoff, historical, read, save, seal, sha
from value_train import ARMS, deploy, write_tensor

DEV_CHECKS=(0,2,4,8,12,16,20,24,28,32)
DEV=OUT/"run/N5"
DATA=RAW/"run/N5"
ROLLOUTS=512
UPDATES=256


def seeds(kind, offset=0, n=None):
    start,total=PILOT_RANGE if kind=="run-pilot" else WORLDS[kind]
    size=total-offset if n is None else n
    assert 0<=offset and offset+size<=total
    return list(range(start+offset,start+offset+size))


def model_at(arm, candidate):
    return deploy(candidate["arm"],candidate["receipt"]) if arm=="C" else None


def value_candidate():
    pool=[]
    for arm in (*ARMS,"N4"):
        directory=arm_directory(arm)
        full=directory/"battle-full.json"
        if not full.exists():
            continue
        r=read(full)
        hard=r["panels"]["Hard"]["compared"]["JB"]["Hard"]
        normal=r["panels"]["Natural"]["compared"]["JB"]["Ordinary"]
        o=hard["outcome"]
        if hard["mean"]>0 and o["rescued"]>=o["new_deaths"] and normal["mean"]>=-.25:
            point=read(directory/"points"/f'{r["step"]:05}.json')
            pool.append(dict(arm=arm,step=r["step"],receipt=point,hard=hard["mean"],ci95=hard["ci95"],
                             ordinary=normal["mean"],throughput=r["panels"]["Hard"]["battles_per_second"]))
    return max(pool,key=lambda x:(x["hard"],x["throughput"],-x["step"])) if pool else None


def digest(pth):
    return dict(path=pth.relative_to(RAW).as_posix(),sha256=sha(pth))


def summarize(ids, rows, wall, *, pins):
    by={r["seed"]:r for r in rows}
    assert set(by)<=set(ids) and len(by)==len(rows)
    outcome=Counter(by[s]["status"] if s in by else "UnattemptedAtCutoff" for s in ids)
    verified=[r for r in rows if r["native_verified"]]
    clear=[r for r in verified if r["clear"]]
    def avg(seq):
        return mean(seq) if seq else None
    return dict(allocated=len(ids),completed=len(rows),verified=len(verified),status=dict(outcome),
        clears=len(clear),boss_reached=sum(r["reached"] for r in verified),boss_wins=sum(r["boss_win"] for r in verified),
        hp_on_clear=avg([r["hp"] for r in clear]),loss_per_verified=avg([r["loss"] for r in verified]),
        fight_count=sum(r["fights"] for r in verified),potions_per_verified=avg([r["potions"] for r in verified]),
        menus=sum(len(r["picked"]) for r in verified),sampled_decisions=sum(r["outside_decisions"] for r in verified),
        transitions=sum(r["transitions"] for r in verified),seconds=wall,
        worlds_per_second=len(rows)/max(wall,1e-9),files=pins)


def comparative(reference, current, ids):
    def by_seed(f):
        out = {}
        for pin in f["files"]:
            pth=RAW/pin["path"]
            assert sha(pth)==pin["sha256"]
            out.update({r["seed"]:int(r.get("clear",False)) for r in read(pth)["rows"]})
        return out
    a,b=map(by_seed,(reference,current))
    diff=np.array([b.get(i,0)-a.get(i,0) for i in ids])
    rng=np.random.default_rng(20261206)
    indices=rng.integers(len(ids),size=(3000,len(ids)))
    return dict(mean=float(diff.mean()),ci95=np.quantile(diff[indices].mean(1),[.025,.975]).tolist(),
                rescued=int((diff==1).sum()),lost=int((diff==-1).sum()))


def execute(label, arm, assets, ids, stop, lanes, *, candidate=None, model=None,sample=False):
    return_path=DEV/(label+".json")
    if return_path.exists():
        restored=read(return_path)
        assert restored["seeds"]==ids and restored["backend"]==arm
        if restored["allocated"]==restored["completed"]:
            return restored
    def extra(world, decisions, proof):
        d=dict(tape=world["tape"],proof=proof)
        if sample:
            d["choices"]=decisions
            assert len(world["picks"])==len(decisions)
        return d
    initial_shards=sorted((DATA/label).glob("*.json.gz"))
    workers=ActWorkers(arm,assets,model_at(arm,candidate),model)
    t=perf_counter()
    rows=[];files=[]
    for path,result in run_shards(workers,ids,DATA/label,lanes=lanes,stop=stop,sample=sample,project=extra):
        rows.extend(result["rows"]);files.append(digest(path))
    wall=perf_counter()-t
    evidence="same invocation from launch to verified shard completion"
    original_stage=DEV/"baseline-B.json"
    if label=="baseline-C" and len(initial_shards)==len(files) and len(rows)==len(ids) and original_stage.exists():
        end_existing=max(path.stat().st_mtime for path in initial_shards)
        wall=max(wall,end_existing-original_stage.stat().st_mtime)
        evidence="reconstructed from frozen B completion and final C shard after Windows scratch cleanup retry"
    measured=dict(summarize(ids,rows,wall,pins=files),backend=arm,seeds=ids,timing_evidence=evidence)
    save(return_path,measured)
    print("N5",label,"clears",measured["clears"],"/",len(ids),"proven",measured["verified"],flush=True)
    return measured


def frozen_plan(assets):
    return seal(DEV/"contract.json",dict(source_contract=sha(CONTRACT),assets=assets,
                evaluation=WORLDS["N5-dev"],training=WORLDS["N5-train"],pilot=PILOT_RANGE,
                compared=["A-historical-12A.1","B-JB-O96","C-full-guard-research"],
                choose_backend="complete verified N5-dev; most clears; then fastest; keep a reliable A/B if C has no clear gain",
                train_component="card reward including legal skip; remaining out-of-combat REP-5",
                batch=96,algorithm="REP-11C world-balanced observed continuation BCE; no Actor/PPO",
                epsilon=.15, optimizer="restore B-XL@32000 AdamW lr/decay .001, norm cap 2",
                reward="actual native Boss1Clear=1, Death=0; unresolved recorded but not labeled",
                updates_per_generation=UPDATES, rollout_worlds=ROLLOUTS, recent_generations=4,
                steady_checkpoints=DEV_CHECKS, choose_checkpoint="most clears; then Boss arrival; then earlier checkpoint",
                keep_all_attempts=True))


def pilot(lanes):
    freeze_worlds()
    assets=source_pins()
    frozen_plan(assets)
    a,b = [execute("pilot-"+arm,arm,assets,seeds("run-pilot",n=12),cutoff("value_safe"),lanes) for arm in ("A","B")]
    assert a["verified"]==b["verified"]==12


def training_pilot(lanes):
    freeze_worlds()
    assets=source_pins()
    frozen_plan(assets)
    loaded=torch.load(historical.pinned(assets["outside_cards"]),map_location="cpu",weights_only=False)
    model=p.native.learning.Value()
    model.load_state_dict(loaded["model"],strict=True)
    opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.001)
    opt.load_state_dict(loaded["optimizer"])
    starts=seeds("run-pilot",offset=96,n=24)
    experience=execute("pilot-training","B",assets,starts,cutoff("value_safe"),lanes,model=model.eval(),sample=True)
    assert experience["verified"]==len(starts)
    samples=[]; labels=[]
    for pin in experience["files"]:
        for row in read(RAW/pin["path"])["rows"]:
            if row["status"] not in ("Boss1Clear","Death"):
                continue
            for item in row["choices"]:
                family,states=card_family(item["public"])
                samples.append((family,states[item["choice"]]))
                labels.append(float(row["status"]=="Boss1Clear"))
    assert len(samples)>=48 and set(labels)=={0.,1.}
    first=model(*p.native.learning.packed(samples[:96],"cpu"))
    loss=F.binary_cross_entropy_with_logits(first,torch.tensor(labels[:96]))
    opt.zero_grad();loss.backward()
    norm=torch.nn.utils.clip_grad_norm_(model.parameters(),2.,error_if_nonfinite=True)
    opt.step()
    assert torch.isfinite(model(*p.native.learning.packed(samples[:2],"cpu"))).all()
    seal(DEV/"training-preflight.json",dict(proven=experience["verified"],native_decisions=len(samples),
                 gradient_l2=float(norm),loss=float(loss.detach()),temporary_updates=1,formal_updates=0))


def choose_baseline(assets,stop,lanes):
    pin=DEV/"backend.json"
    if pin.exists():
        return read(pin)
    c=value_candidate()
    seal(DEV/"baseline-plan.json",dict(candidate=c, baseline=["A","B"], worlds=WORLDS["N5-dev"]))
    ids=seeds("N5-dev")
    arms=["A","B"]+(["C"] if c else [])
    results={a:execute("baseline-"+a,a,assets,ids,stop,lanes,candidate=c) for a in arms}
    complete=[a for a,s in results.items() if s["verified"]==len(ids)]
    if not {"A","B"}.intersection(complete):
        raise RuntimeError("No reliable paired Act-I baseline completed")
    winner=max([a for a in complete if a in ("A","B")],key=lambda a:(results[a]["clears"],-results[a]["seconds"]))
    if "C" in complete and results["C"]["clears"]>results[winner]["clears"]:
        winner="C"
    pair={a+"-"+b:comparative(results[b],results[a],ids) for j,a in enumerate(arms) for b in arms[:j]}
    record=dict(winner=winner,candidate=c,paired=pair,results=results,total_panel=len(ids))
    seal(pin,record)
    return record


def repair_candidate(lanes):
    frozen=read(DEV/"baseline-plan.json")
    assert frozen["candidate"] is not None
    original=read(DEV/"backend.json")
    assert original["results"]["C"]["verified"]==0
    ids=seeds("N5-dev")
    recovered=execute("baseline-C-recovery","C",source_pins(),ids,cutoff("run_safe"),lanes,
                      candidate=frozen["candidate"])
    assert recovered["verified"]==len(ids)
    results=dict(original["results"],C=recovered)
    old=original["winner"]
    direction={f"C-{a}":comparative(results[a],recovered,ids) for a in ("A","B")}
    winner="C" if recovered["clears"]>results[old]["clears"] else old
    corrected=dict(original,winner=winner,
                   paired=dict(original["paired"],**direction),results=results)
    seal(DEV/"backend-recovery.json",dict(original=original,corrected=corrected,
         issue="ambiguous module resolved to old ComboNight implementation; retry was on exactly the same seeds and weights",
         trainer_restart_needed=winner!=old))
    if winner==old:
        save(DEV/"backend.json",corrected)
    print("Same-seed C recovery",recovered["clears"],"corrected winner",winner,flush=True)


def latest():
    existing=sorted((DEV/"points").glob("*.json"))
    return read(existing[-1]) if existing else None


def train_state(assets, model, opt, rng):
    restored=latest()
    if restored:
        path=RAW/restored["training"]["path"]
        assert sha(path)==restored["training"]["sha256"]
        state=torch.load(path,map_location="cuda",weights_only=False)
        assert state["contract"]==sha(DEV/"contract.json")
        rng.setstate(state["sampler"])
        torch.set_rng_state(state["rng_cpu"].cpu())
        torch.cuda.set_rng_state(state["rng_cuda"].cpu())
    else:
        state=torch.load(historical.pinned(assets["outside_cards"]),map_location="cuda",weights_only=False)
        assert state["step"]==32000
    model.load_state_dict(state["model"],strict=True)
    opt.load_state_dict(state["optimizer"])
    return restored["generation"] if restored else 0


def learn_worlds(last, current):
    # Round-local ordinary draws are weighted by world. No guessed labels are added.
    indexes=range(max(1,last-3),last+1)
    all_samples=[]
    for generation in indexes:
        pth=DEV/f"train-{generation:03}.json"
        p_summary=read(pth) if generation != last else current
        for pin in p_summary["files"]:
            source=RAW/pin["path"]
            assert sha(source)==pin["sha256"]
            for r in read(source)["rows"]:
                if r["status"] not in ("Boss1Clear","Death") or not r.get("choices"):
                    continue
                choices=[]
                for record in r["choices"]:
                    f,states=card_family(record["public"])
                    choices.append((f,states[record["choice"]]))
                all_samples.append((choices,float(r["status"]=="Boss1Clear")))
    return all_samples


def save_checkpoint(generation, model, opt, rng, rec):
    weights={k:t.detach().cpu() for k,t in model.state_dict().items()}
    base=DATA/"checkpoints"
    state=dict(model=weights,optimizer=opt.state_dict(),sampler=rng.getstate(),rng_cpu=torch.get_rng_state(),
               rng_cuda=torch.cuda.get_rng_state(),contract=sha(DEV/"contract.json"),generation=generation)
    opt_ref=write_tensor(base/f"train-{generation:03}.pt",state)
    model_ref=write_tensor(base/f"deploy-{generation:03}.pt",dict(model=weights,contract=state["contract"],generation=generation))
    entry=dict(generation=generation,training=opt_ref,deployment=model_ref,**rec)
    save(DEV/"points"/f"{generation:03}.json",entry)
    return entry


def train(end,lanes):
    freeze_worlds()
    assets=source_pins()
    frozen_plan(assets)
    backend=choose_baseline(assets,end,lanes)
    winner=backend["winner"]
    init=backend["results"][winner]
    model=p.native.learning.Value().cuda()
    opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.001)
    rng=random.Random(221206)
    step=train_state(assets,model,opt,rng)
    by=read(DEV/"learning.json") if (DEV/"learning.json").exists() else {"best":0,"points":{"0":init}}
    if not latest():
        save_checkpoint(0,model,opt,rng,dict(optimizer_updates=0))
    total=step
    for generation in range(step+1,DEV_CHECKS[-1]+1):
        if time()+240>=end:
            break
        started=perf_counter()
        cpu=deepcopy(model).eval().cpu()
        roll=execute(f"train-{generation:03}",winner,assets,
                     seeds("N5-train", (generation-1)*ROLLOUTS, ROLLOUTS),end,lanes,
                     candidate=backend["candidate"],model=cpu,sample=True)
        corpus=learn_worlds(generation,roll)
        if len(corpus)<96 or time()+60>=end:
            break
        model.train()
        losses=[]
        for _ in range(UPDATES):
            drawn=rng.choices(corpus,k=96)
            examples=[rng.choice(choices) for choices,_ in drawn]
            y=torch.tensor([v for _,v in drawn],device="cuda",dtype=torch.float32)
            prediction=model(*p.native.learning.packed(examples,"cuda"))
            loss=F.binary_cross_entropy_with_logits(prediction,y)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),2.,error_if_nonfinite=True)
            opt.step()
            losses.append(float(loss.detach()))
        cp=save_checkpoint(generation,model,opt,rng,dict(
            optimizer_updates=generation*UPDATES,rollout=roll["allocated"],verified=roll["verified"],
            online_decisions=roll["sampled_decisions"],unique_training_worlds=len(corpus),effective=UPDATES*96,
            loss=mean(losses),seconds=perf_counter()-started))
        total=generation
        if generation not in DEV_CHECKS or time()+130>=end:
            continue
        cpu=deepcopy(model).eval().cpu()
        point=execute(f"dev-{generation:03}",winner,assets,seeds("N5-dev"),end,lanes,
                      candidate=backend["candidate"],model=cpu)
        if point["verified"]==point["allocated"]:
            point["vs_initial"]=comparative(init,point,point["seeds"])
            by["points"][str(generation)]=point
            by["best"]=int(max(by["points"],key=lambda k:(by["points"][k]["clears"],by["points"][k]["boss_reached"],-int(k))))
            save(DEV/"learning.json",by)
    by["last"]=total
    save(DEV/"learning.json",by)
    save(DEV/"end.json",dict(backend=winner,best=read(DEV/"points"/f'{by["best"]:03}.json'),latest=latest(),
                             evaluations=sorted(map(int,by["points"])),finish=time()))


def await_value():
    while time()+420<cutoff("value_safe"):
        if (OUT/"value/N4-skipped.json").exists() or (arm_directory("N4")/"battle-full.json").exists():
            return
        sleep(15)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("mode",choices=("pilot","training-pilot","repair-c","train"))
    cli.add_argument("--lanes",type=int,default=10)
    args=cli.parse_args()
    torch.set_num_threads(1)
    if args.mode=="pilot":
        pilot(args.lanes)
    elif args.mode=="training-pilot":
        training_pilot(args.lanes)
    elif args.mode=="repair-c":
        repair_candidate(args.lanes)
    else:
        await_value()
        phase=DEV/"clock.json"
        if not phase.exists():
            now=time()
            seal(phase,dict(start=now,end=min(now+7200,cutoff("run_safe")-9000)))
        train(read(phase)["end"],args.lanes)
