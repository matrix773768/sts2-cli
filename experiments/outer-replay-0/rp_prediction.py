"""Exploratory diagnostics on the already frozen parent sample. No model selection."""
from collections import defaultdict
from itertools import combinations
from statistics import fmean
from rp_model import apply
from rp_report import bootstrap


def paired_change(values):
    return dict(worlds=len(values),mean=fmean(values),interval=bootstrap(values),
                above=sum(x>0 for x in values),below=sum(x<0 for x in values))


def analyze(data,model,evaluation):
    cfg=data["config"]
    assert cfg["model"]==evaluation["weights"]
    assert not set(model["counts"]).intersection(map(str,cfg["seeds"]))
    pairs=defaultdict(lambda:defaultdict(list))
    errors=defaultdict(lambda:defaultdict(list))
    builds={}
    for group in data["groups"]:
        if group["arm"]!=cfg["parent"]:
            continue
        seed=group["seed"]
        seen=set()
        rows=[]
        for item in group["rows"]:
            if not item["inside"] or "training" not in item:
                continue
            row=item["training"]
            if row["id"] in seen:
                continue
            seen.add(row["id"])
            x=row["features"]
            y=fmean(v[0] for v in row["labels"].values())
            rows.append((row["act"],row["floor"],y,apply(model,x),x["n"]))
            for e,label in row["labels"].items():
                for n,task in enumerate(("hp","win")):
                    pred=apply(model,x,e,task)
                    prior=model[task]["mean"].get(e,.5)
                    effect=(pred-label[n])**2-(prior-label[n])**2
                    errors[task][seed].append(effect)
                    if row["act"]==3 and e.endswith("_BOSS"):
                        errors["third_boss_"+task][seed].append(effect)
        builds[str(seed)]=len(rows)
        for a,b in combinations(rows,2):
            if a[0]!=b[0] or abs(a[2]-b[2])<.20:
                continue
            def correct(i):
                return .5 if a[i]==b[i] else float((a[i]-b[i])*(a[2]-b[2])>0)
            hit=(correct(3),correct(1),correct(4))
            pairs["all"][seed].append(hit)
            pairs["same_floor" if a[1]==b[1] else "other_floor"][seed].append(hit)
    results={}
    for label,worlds in sorted(pairs.items()):
        stats=[]
        for seed,values in sorted(worlds.items()):
            scores=list(map(fmean,zip(*values)))
            stats.append(dict(seed=seed,pairs=len(values),model=scores[0],floor=scores[1],size=scores[2]))
        results[label]=dict(per_seed=stats,pairs=sum(s["pairs"] for s in stats),worlds=len(stats),
            means={k:fmean(t[k] for t in stats) for k in ("model","floor","size")},
            over_floor=paired_change([t["model"]-t["floor"] for t in stats]))
    assert results["all"]["pairs"]==sum(t["pairs"] for t in evaluation["stats"])
    assert abs(results["all"]["means"]["model"]-evaluation["aggregate"]["order"])<1e-12
    return dict(interpretation="Exploratory after model lock. Errors are model MSE minus enemy prior MSE.",
        builds=builds,comparisons=results,errors={k:paired_change([fmean(v) for v in d.values()])
                                              for k,d in sorted(errors.items())})
