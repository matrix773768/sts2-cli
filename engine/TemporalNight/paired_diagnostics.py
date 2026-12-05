"""Paired change for each matched comparison on the exact same public worlds."""
import importlib.util
from time import sleep, time

import numpy as np

from night_paths import OUT, RAW, REPO, arm_directory, cutoff, historical, read, save, sha


def pins(arm,step):
    folder=historical.OUT if arm=="original" else arm_directory(arm)
    root=historical.RAW if arm=="original" else RAW
    stamp=read(folder/"prediction"/f"{step:05}.json")
    item=(root/stamp["raw"]) if arm=="original" else (root/stamp["raw"]["path"])
    assert sha(item)==(stamp["raw_sha256"] if arm=="original" else stamp["raw"]["sha256"])
    return read(item)


def clustered(ref_scores,scores,truth,source):
    axis=np.triu_indices(4,1)
    xp,yp=axis
    target=truth[:,xp]-truth[:,yp]
    err_r=ref_scores-truth
    err_m=scores-truth
    pair_r=(ref_scores[:,xp]-ref_scores[:,yp]-target)**2
    pair_m=(scores[:,xp]-scores[:,yp]-target)**2
    # Store each source world's sufficient statistics. All roots from either room
    # owned by that source are always drawn together.
    w,inv=np.unique(source,return_inverse=True)
    cells=np.stack([np.bincount(inv,weights=z,minlength=len(w)) for z in (
        np.ones(len(source)),(err_r**2).mean(1),(err_m**2).mean(1),pair_r.mean(1),pair_m.mean(1),pair_r[:,0],pair_m[:,0],
    )],1)
    def formula(z):
        av=z[:,1:]/z[:,0,None]
        return np.sqrt(av[:,1::2])-np.sqrt(av[:,::2])
    point=formula(cells.sum(0,keepdims=True))[0]
    rng=np.random.default_rng(12082026)
    reps=[]
    for _ in range(30):
        ix=rng.integers(len(w),size=(100,len(w)))
        reps.append(formula(cells[ix].sum(1)))
    both=np.concatenate(reps)
    return dict(roots=len(source),worlds=len(w),
        changes={k:dict(mean=float(point[i]),ci95=np.quantile(both[:,i],[.025,.975]).tolist())
                 for i,k in enumerate(("absolute_rmse","all_pairs_rmse","near_rmse"))})


def predictions(arm,ref,step,ref_step,facts):
    a,b=pins(ref,ref_step),pins(arm,step)
    result={}
    for subset,group in facts.items():
        y=np.asarray([q["hp"] for q in group])
        source=np.asarray([q["seed"] for q in group],np.int64)
        rooms=np.asarray([q["room"] for q in group])
        p,q=(np.asarray(s[subset],np.float64) for s in (a,b))
        assert p.shape==q.shape==y.shape and p.shape[1]==4
        mask={"all":np.ones(len(group),bool),**{room:rooms==room for room in set(rooms)}}
        result[subset]={name:clustered(p[ok],q[ok],y[ok],source[ok]) for name,ok in mask.items()}
    return result


def record(arm, stage, step, panel):
    root=historical.OUT if arm=="original" else arm_directory(arm)
    raw=historical.RAW if arm=="original" else RAW/"value"/arm
    path=root/"battle"/stage/f"{step:05}"/panel/"result.json"
    if not path.exists():
        return None
    receipt=read(path)["records"]
    p=raw/receipt["path"]
    assert sha(p)==receipt["sha256"]
    rows=read(p)
    return {(r["seed"],r["offset"]):r for r in rows}


def compare_battle(arm,ref,step,ref_step,stage):
    spec=importlib.util.spec_from_file_location("night_paired_hard_metrics",REPO/"engine/HardBattle/metrics.py")
    metrics=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(metrics)
    output={}
    for panel in ("Hard","Natural"):
        a=record(ref,stage,ref_step,panel);b=record(arm,stage,step,panel)
        if a is None or b is None:
            continue
        assert a.keys()==b.keys()
        subset={"Hard":set(("Elite","Boss")),"Elite":{"Elite"},"Boss":{"Boss"},
                "Natural":None,"Ordinary":{row["room"] for row in b.values()}-{"Elite","Boss"}}
        global_names=("Hard","Elite","Boss") if panel=="Hard" else ("Natural","Ordinary")
        for name in global_names:
            keys=[k for k in b if subset[name] is None or b[k]["room"] in subset[name]]
            output[name]=metrics.measure([b[k] for k in keys],[a[k] for k in keys],name=="Hard")
    return output


def run():
    while time()+120<cutoff("value_safe"):
        if (arm_directory("N4")/"battle-full.json").exists() or (OUT/"value/N4-skipped.json").exists():
            break
        sleep(22)
    steps=[("N2","N1",n,n) for n in (40960,49152,57344,65536)]
    steps += [(a,"original",n,n) for a in ("B","T1") for n in historical.STEPS]
    parent=arm_directory("N4")/"parent.json"
    if parent.exists():
        winner=read(parent)["winner"]
        steps.extend(("N4",winner["arm"] or "original",n,winner["step"]) for n in (4096,8192,16384))
    input_path=OUT/"value/prediction-index.json"
    if not input_path.exists():
        return
    pin=read(input_path)
    f=RAW/pin["path"]
    assert sha(f)==pin["sha256"]
    facts=read(f)
    out={}
    for a,b,step1,step0 in steps:
        roots=[historical.OUT if name=="original" else arm_directory(name) for name in (a,b)]
        if not all((root/"prediction"/f"{s:05}.json").exists() for root,s in zip(roots,(step1,step0),strict=True)):
            continue
        tag=f"{a}/{step1}-{b}/{step0}"
        out[tag]=dict(prediction=predictions(a,b,step1,step0,facts),
                      screen=compare_battle(a,b,step1,step0,"screen"),
                      full=compare_battle(a,b,step1,step0,"full"))
    for a,b in (("N2","N1"),("B","T1"),("N4","original")):
        p0=historical.OUT if b=="original" else arm_directory(b)
        p1=arm_directory(a)
        x=p0/"battle-full.json";y=p1/"battle-full.json"
        if x.exists() and y.exists():
            s0,s1=read(x)["step"],read(y)["step"]
            out[f"selected {a}-{b}"]=dict(full=compare_battle(a,b,s1,s0,"full"),steps=[s1,s0])
    save(OUT/"value/matched-comparisons.json",out)
    print("Paired prediction and native comparisons",len(out),flush=True)


if __name__=="__main__":
    run()
