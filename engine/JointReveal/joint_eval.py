"""Freeze a matched checkpoint and R thresholds on the primary folds."""
from collections import defaultdict
from itertools import combinations,product
from time import perf_counter

import numpy as np
import torch

from joint_paths import ARMS,OUT,SEARCH21,read,save,sha
from draw_fit import state
from general_fit import predict as frozen_r_predict
from joint_cache import read_cache
from joint_metrics import hp_baseline,metrics,predict
from joint_model import restoration
from general_metrics import ph,summary


def close_policy(row):
    return row["change"]>=5 and row["gain"]>0 and row["rescue"]>=row["added"]


def r_screen(fit,probe):
    step=str(fit["chosen"])
    result={}
    for a in ARMS:
        primary=probe["points"][step][a]["primary"]["r_and_cr"]["policies"]
        eligible=[]
        for threshold in (0,1,2):
            val=primary.get(f"gate/{threshold}")
            if val is not None and close_policy(val):
                eligible.append((val["gain"],threshold))
        result[a]=dict(checkpoint=fit["points"][step][a],step=fit["chosen"],
                       threshold=max(eligible)[1] if eligible else None)
    return result


def contrast(a,b):
    forms=(
       (a["r_and_cr"].get("paired",{}),b["r_and_cr"].get("paired",{})),
       (a["paired_joint"],b["paired_joint"]),
    )
    out={}
    for first,second in forms:
        for k in sorted(first.keys()&second.keys()):
            aa={r["id"]:r for r in first[k]}
            bb={r["id"]:r for r in second[k]}
            if set(aa)!=set(bb):continue
            diffs=[]
            for i,r in aa.items():
                y=bb[i]
                if r["reference"]!=y["reference"]:break
                diffs.append(dict(r,move=r["chosen"]!=y["chosen"],gain=r["gain"]-y["gain"],
                    rescue=r["rescue"]-y["rescue"],added=r["added"]-y["added"],potion=r["potion"]-y["potion"]))
            else:out[k]=summary(diffs)
    return out


def rmse_contrast(records,left,right):
    """Bootstrap differences of predictive RMSE using identical held-out worlds."""
    cells=defaultdict(lambda:defaultdict(lambda:np.zeros(3)))
    for row,one,two in zip(records,left,right,strict=True):
        seed=row["root"]["seed"]
        holdout=row["folds"]["holdout"]
        design=row["folds"]["primary"]
        def append(k,a,b):
            cells[k][seed]+=(a*a,b*b,1)
        for kind in ("c","r"):
            for a,p in one[kind].items():
                if kind=="c" and row["c_actions"][a]["terminal"]:continue
                actual=float(ph(holdout,a).mean())
                append(kind+"_abs",p-actual,two[kind][a]-actual)
        for label,ka,kb,pairs in (("CC","c","c",combinations(one["c"],2)),
                                  ("RR","r","r",combinations(one["r"],2)),
                                  ("CR","c","r",product(one["c"],one["r"]))):
            for a,b in pairs:
                truth=float((ph(holdout,a)-ph(holdout,b)).mean())
                ea=one[ka][a]-one[kb][b]-truth
                eb=two[ka][a]-two[kb][b]-truth
                append(label,ea,eb)
                if abs((ph(design,a)-ph(design,b)).mean())<=2:append(label+"/near",ea,eb)
    worlds=sorted({r["root"]["seed"] for r in records})
    rng=np.random.default_rng(131330)
    index=rng.integers(len(worlds),size=(3000,len(worlds)))
    results={}
    for name,rows in cells.items():
        values=np.stack([rows.get(s,np.zeros(3)) for s in worlds])
        total=values.sum(0)
        draw=values[index].sum(1)
        d=draw[draw[:,2]>0]
        change=np.sqrt(d[:,0]/d[:,2])-np.sqrt(d[:,1]/d[:,2])
        point=np.sqrt(total[:2]/total[2])
        results[name]=dict(delta=float(point[0]-point[1]),ci=np.quantile(change,[.025,.975]).tolist(),
                           n=int(total[2]),worlds=len(rows))
    return results


def frozen_comparison(dev,checkpoint):
    """Preserve original C tie scores and the archived R1-P FP32 feature path."""
    old=state(read(SEARCH21/"coverage.json")["feature"])["cache"]
    pred=frozen_r_predict(restoration(checkpoint).r,old,old["records"]["dev"])
    assert [x["root"]["id"] for x in dev]==[x["root"]["id"] for x in old["records"]["dev"]]
    return [dict(c=r["det"],r=v) for r,v in zip(dev,pred,strict=True)]


def run():
    torch.set_num_threads(1)
    started=perf_counter()
    fit=read(OUT/"fit.json")
    points=read(OUT/"fit-progress.json")
    arms=r_screen(fit,points)
    save(OUT/"selection.json",dict(arms=arms,shared_step=fit["chosen"],primary=sha(OUT/"fit-progress.json"),
        select_score=fit["score"],ordinary_guard=-.25,death_guard="rescue >= new deaths",
        release="paired mean >0 and lower world-clustered interval >=0 with at least five changes"))
    data,_=read_cache()
    dev=data["records"]["dev"]
    base=metrics(dev,hp_baseline(dev),"holdout")
    historical=frozen_comparison(dev,fit["points"]["0"]["R2"])
    old=metrics(dev,historical,"holdout")
    result={}
    contrasts={}
    for step,matched in fit["points"].items():
        out={}
        predictions={}
        for arm,weight in matched.items():
            model=restoration(weight)
            payload=predict(model,data["tensors"],dev)
            predictions[arm]=payload
            out[arm]=metrics(dev,payload,"holdout")
        result[step]=out
        contrasts[step]=dict(shared=contrast(out["R2"],out["F-Joint"]),
            joint=contrast(out["F-Joint"],old),r2_hp=contrast(out["R2"],base),frozen_hp=contrast(out["F-Joint"],base),
            errors_shared=rmse_contrast(dev,predictions["R2"],predictions["F-Joint"]),
            errors_joint=rmse_contrast(dev,predictions["F-Joint"],historical))
        print("review matched step",step,flush=True)
    for arm,v in arms.items():
        threshold=v["threshold"]
        val=None
        accepted=False
        if threshold is not None:
            val=result[str(v["step"])][arm]["r_and_cr"]["policies"][f"gate/{threshold}"]
            accepted=close_policy(val) and val["ci"] is not None and val["ci"][0]>=0
        v.update(offline_qualified=accepted,holdout=val)
    save(OUT/"evaluation.json",dict(arms=arms,points=result,historical=old,hp_baseline=base,
                contrasts=contrasts,shared_step=fit["chosen"],elapsed=perf_counter()-started))
    print("offline screen",arms,flush=True)


if __name__=="__main__":run()
