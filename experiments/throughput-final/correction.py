"""Paired multifidelity variance per CPU. The target is an expectation, never a new tape."""
from collections import defaultdict
from pathlib import Path
from statistics import fmean
import os
import sys
import numpy as np
from common import Archive, ASSET, EXTERNAL, HERE, TP8, read, sha, write
from analyze import validate_file

TARGETS=("hp","delta_skip","boss_win_delta")


def design(vy,vx,cov,cy,cx):
    if vy<=0 or vx<=0:
        return 0.,0.
    beta=cov/vx
    shared=cov**2/vx
    if shared<=0:
        return 0.,0.
    count_ratio=min(100.,max(1.,(shared*cy/(max(vy-shared,1e-10)*cx))**.5))
    if efficiency([vy,vx,cov,cy,cx],beta,count_ratio)<=1:
        return 0.,0.
    return beta,count_ratio


def efficiency(stats,beta,ratio):
    if not ratio:
        return 1.
    vy,vx,cov,cy,cx=stats
    shared=2*beta*cov-beta**2*vx
    variance=vy-shared+shared/ratio
    return vy*cy/(variance*(cy+ratio*cx))


def crossfit(group):
    seeds=sorted(group,key=lambda s:sha(f"final/cv-split/{s}".encode()))
    # Alternate within act to preserve design proportions regardless of seed order.
    parts={}
    for act in (1,2):
        subset=[s for s in seeds if group[s][0]==act]
        assert len(subset)==12
        parts.update({s:i%2 for i,s in enumerate(subset)})
    arr=np.asarray([group[s][1] for s in seeds])
    pooled=arr.mean(axis=0)
    target=np.zeros(len(seeds))
    baseline=arr[:,0]*pooled[3]
    rules=[]
    for k in (0,1):
        test=np.asarray([parts[s]==k for s in seeds])
        train=arr[~test].mean(axis=0)
        beta,ratio=design(*train)
        vy,vx,cov,cy,cx=arr[test].mean(axis=0)
        shared=2*beta*arr[test,2]-beta**2*arr[test,1]
        target[test]=(arr[test,0]-shared+shared/ratio)*(cy+ratio*cx) if ratio else arr[test,0]*cy
        baseline[test]=arr[test,0]*cy
        rules.append(dict(fold=k,beta=beta,cheap_per_teacher=ratio,held_costs=[cy,cx],
                         held_efficiency=efficiency([vy,vx,cov,cy,cx],beta,ratio)))
    # Conditional interval over menus; keep the already selected rules fixed.
    rng=np.random.default_rng(20261211)
    draws=rng.integers(0,len(arr),size=(6000,len(arr)))
    lo,hi=np.quantile(baseline[draws].mean(1)/target[draws].mean(1),[.025,.975])
    vy,vx,cov,cy,cx=pooled
    best=design(*pooled)
    return dict(menus=len(seeds),within_variance_teacher=vy,within_variance_cheap=vx,
                correlation=cov/(vy*vx)**.5 if vy*vx else None,cy_ms=cy,cx_ms=cx,
                pooled_fitted_efficiency=efficiency(pooled,*best),
                crossfit_efficiency=baseline.mean()/target.mean(),ci=[lo,hi],rules=rules)


def one(arm,arc):
    folder=EXTERNAL/("menu-"+arm)
    roster=read(folder/"panel.json.gz")["cases"]
    cases={c["id"]:c for c in roster}
    assert len(cases)==1920
    old={r["id"]:r for r in arc.get(TP8/"cap-mix-o96-first/tp8-validated.json.gz")["rows"]}
    full=arc.get(TP8/"capacity-mixed-performance.json")["jobs"]["cap-mix-o96-first"]
    other=full["warm_cpu_s"]*1000/full["n"]-sum(full["role_ms"][k] for k in ("collector_ns","host_ns","proof_ns"))
    job=read(folder/"result.json")
    phase,=job["phases"]
    n=phase["completed"]
    assert n==len(cases) and read(next((folder/"jobs").glob("*.json")))["active_after"]==0
    costs,seen=[],set()
    cells=defaultdict(dict)
    for path in sorted(folder.glob("lane-*.jsonl")):
        for line in path.read_bytes().splitlines():
            import orjson
            item=orjson.loads(line)
            i=item["id"]
            assert i not in seen
            seen.add(i)
            c=cases[i]
            ref=item["file"]
            raw=(ASSET/ref["path"]).read_bytes()
            assert sha(raw)==ref["sha256"] and len(raw)==ref["bytes"]
            x=validate_file(raw,item,c,arm)
            y=old[i]
            assert y["seed"]==x["seed"]
            cx=sum(item[k][0] for k in ("collector_cpu_cycles","host_cpu_cycles","verifier_cpu_cycles"))/1e6
            cy=(y["collector_ns"]+y["host_ns"]+y["proof_ns"])/1e6+other
            costs.append(cx)
            key=(c["menu"]["seed"],c["act"],c["tier"])
            condition=c["scenario"]["key"]
            options=cells[key].setdefault(condition,{})
            assert c["option"] not in options
            options[c["option"]]=(y["hp"] if y["win"] else 0,x["hp"],float(y["win"]),x["win_pp"]/100,cy,cx)
    assert seen==cases.keys()
    margin=phase["cpu_s"]*1000/n-fmean(costs)
    groups=defaultdict(dict)
    fold_values=defaultdict(dict)
    for (seed,act,tier),keys in cells.items():
        assert len(keys)==(4 if tier=="Boss" else 8) and all(set(v)==set(range(4)) for v in keys.values())
        order=sorted(keys,key=lambda k:sha(f"final/menu-fold/{seed}/{tier}/{k}".encode()))
        array=np.array([[keys[k][i] for i in range(4)] for k in order])
        fold_values[seed][tier]=np.stack([array[::2,:,:2].mean(axis=0),array[1::2,:,:2].mean(axis=0)])
        for target in TARGETS:
            if target=="boss_win_delta" and tier!="Boss":
                continue
            d=array[:,:,:2] if target!="boss_win_delta" else array[:,:,2:4]
            if target!="hp":
                d=d[:,:3]-d[:,3:4]
            # Remove between-deck variation. Covariances are within the very same option
            # or candidate-minus-skip comparison; all candidates share a condition key.
            matrices=np.mean([np.cov(d[:,i,:].T,ddof=1) for i in range(d.shape[1])],axis=0)
            stat=np.array([matrices[0,0],matrices[1,1],matrices[0,1],
                           array[:,:,4].mean(),array[:,:,5].mean()+margin])
            groups[tier,target][seed]=(act,stat)
    for target in ("hp","delta_skip"):
        for seed,(act,ordinary) in groups["N",target].items():
            _,elite=groups["E",target][seed]
            stats=np.concatenate([(4*ordinary[:3]+elite[:3])/9,ordinary[3:]+elite[3:]])
            groups["N2E1",target][seed]=(act,stats)
    performance={}
    for tier in ("N","E","Boss","N2E1"):
        deltas=[]
        matches=0
        for seed,by_room in fold_values.items():
            folds=(2*by_room["N"]+by_room["E"])/3 if tier=="N2E1" else by_room[tier]
            both=[]
            for first in (0,1):
                teacher,cheap=np.argmax(folds[first],axis=0)
                matches+=int(teacher==cheap)
                both.append(folds[1-first,cheap,0]-folds[1-first,teacher,0])
            deltas.append(fmean(both))
        values=np.array(deltas)
        rng=np.random.default_rng(20261211)
        draws=rng.integers(0,len(values),size=(6000,len(values)))
        performance[tier]=dict(menus=len(values),same_choices=matches,opportunities=2*len(values),
            held_teacher_hp_delta=values.mean(),ci=np.quantile(values[draws].mean(1),[.025,.975]).tolist())
    return dict(n=n,menus=len(cells)//3,target_definitions=TARGETS,independent_fold_choices=performance,
                warm=n*1e9/phase["wall_ns"],warm_ms=phase["cpu_s"]*1000/n,
                estimates={f"{tier}/{target}":crossfit(vals) for (tier,target),vals in groups.items()})


if __name__=="__main__":
    arc=Archive()
    out={arm:one(arm,arc) for arm in ("actor","o8")}
    write(Path(os.environ["TP_FINAL_HOME"])/"correction.json",out)
