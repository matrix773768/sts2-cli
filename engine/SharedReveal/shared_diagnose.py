"""Post-selection isolation of the frozen C anchor, F fit and retained-route coverage."""
from collections import Counter,defaultdict
from statistics import mean

import numpy as np
import torch

from shared_paths import OUT,open_pin,read,save,sha
from analysis_search import cluster_interval


def summary(rows):
    if not rows:return dict(n=0)
    gain,interval=cluster_interval(rows)
    return dict(n=len(rows),gain=gain,ci=interval,changed=sum(k["chosen"]!="F" for k in rows),
                rescued=sum(k["rescued"] for k in rows),added=sum(k["added"] for k in rows),rows=rows)


def result(r, chosen):
    q=r["routes"]["holdout"]
    w=r["wins"]["holdout"]
    new=np.asarray(w[chosen],dtype=bool)
    old=np.asarray(w["F"],dtype=bool)
    return dict(seed=r["seed"],room=r["room"],id=r["id"],chosen=chosen,
        gain=float(np.mean(np.asarray(q[chosen])-np.asarray(q["F"]))),
        rescued=int(np.sum(new&~old)),added=int(np.sum(~new&old)))


def run():
    locked=read(OUT/"offline-selection.json")
    current=read(OUT/"offline.json")
    model=current["replay_model"]
    predictions=read(OUT/"fit-primary.json")["points"][str(model["step"])][model["arm"]]["prediction"]
    index=read(OUT/"feature-index.json")
    origin=index["asset"]
    names={}
    coverage=defaultdict(Counter)
    for pin in index["groups"]:
        recipe=read(open_pin(pin["recipe"]))
        rows={}
        for r in recipe["routes"]:
            if "context" not in r:
                continue
            family=r["id"];kind=r["kind"];event=r["event"] or "no_immediate_barrier"
            rows[family]=f"{family}/{kind}/{event}"
            coverage[pin["split"]][rows[family]]+=1
        names[pin["id"]]=rows
    dev=torch.load(open_pin(origin),map_location="cpu",weights_only=False)["groups"]["dev"]
    group=defaultdict(list)
    decomposition=[]
    typed=defaultdict(list)
    for r,p in zip(dev,predictions,strict=True):
        primary,secondary=r["routes"]["primary"],r["routes"]["holdout"]
        av=lambda fold,k:mean(fold[k])
        avg={k:av(primary,k) for k in primary}
        fore=dict(zip(r["r_kind"],p,strict=True))
        for key,guess in fore.items():
            fact=names[r["id"]][key]
            error=guess-av(secondary,key)
            if key=="F":
                pair=av(secondary,r["d"])-av(secondary,"F")
                pair_guess=r["d_scores"][0]-guess
            else:
                pair=av(secondary,key)-av(secondary,"F")
                pair_guess=guess-fore["F"]
            typed[fact].append((error,pair_guess-pair))
        d=r["d"]
        d_options=[q for q in primary if q.startswith("D")]
        best=max(["F"]+d_options,key=lambda k:avg[k])
        options={
          "model_F_frozen_C":d if r["d_scores"][0]>p[0] else "F",
          "observed_F_frozen_C":d if r["d_scores"][0]>avg["F"] else "F",
          "model_F_observed_D":d if avg[d]>p[0] else "F",
          "observed_F_D_fixed":d if avg[d]>avg["F"] else "F",
          "observed_F_all_retained_D":best,
        }
        for code,action in options.items(): group[code].append(result(r,action))
        decomposition.append(dict(seed=r["seed"],room=r["room"],c_error=r["d_scores"][0]-av(secondary,d),
                                  f_error=p[0]-av(secondary,"F")))
        for k in ("R","DR"):
            if k not in primary: continue
            pair=np.asarray(primary[k])-np.asarray(primary["F"])
            independent=np.asarray(secondary[k])-np.asarray(secondary["F"])
            pred=fore[k]-fore["F"]
            item=dict(result(r,k if pred>0 else "F"), raw_delta=float(independent.mean()),
                 pred=pred, independent=float(independent.mean()),error=pred-float(independent.mean()),
                 first=float(pair.mean()))
            group[k+"_fixed_model"].append(item)
            group[k+"_paired_chosen_primary"].append(result(r,k if pair.mean()>0 else "F"))
    parts={k:summary(rows) for k,rows in group.items()}
    errors={}
    for key in ("R","DR"):
        rows=group[key+"_fixed_model"]
        if rows:
            errors[key]=dict(n=len(rows),rmse=float(np.sqrt(mean(v["error"]**2 for v in rows))),
                             phase_gap_rmse=float(np.sqrt(mean((v["first"]-v["independent"])**2 for v in rows))))
    scalars={k:dict(bias=mean(z[k] for z in decomposition),
                    rmse=float(np.sqrt(mean(z[k]**2 for z in decomposition)))) for k in ("c_error","f_error")}
    typed_metrics={k:dict(n=len(v),absolute_rmse=float(np.sqrt(mean(x[0]**2 for x in v))),
                          gap_rmse=float(np.sqrt(mean(x[1]**2 for x in v))),bias=mean(x[1] for x in v))
                   for k,v in typed.items()}
    save(OUT/"error-isolation.json",dict(typed=typed_metrics,typed_coverage=coverage,model=model,selection=sha(OUT/"offline-selection.json"),threshold=0,
        comparisons=parts,error=scalars,optional_routes=errors,rules="offline diagnostic only; truth substitutions use primary, returns use independent fold"))
    print({k:(v.get("n"),v.get("gain"),v.get("ci")) for k,v in parts.items()},scalars,errors,coverage,flush=True)


if __name__=="__main__":run()
