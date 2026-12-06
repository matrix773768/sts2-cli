"""Public strata and independent same-root policy estimates."""
from collections import defaultdict
from statistics import mean
from itertools import combinations

import numpy as np

from analysis_search import cluster_interval


def quant(errors):
    x=np.asarray(errors,dtype=float)
    if not len(x):return dict(n=0)
    return dict(n=len(x),rmse=float(np.mean(x*x)**.5),mae=float(np.mean(abs(x))),bias=float(x.mean()))


def ph(x,name):
    return np.asarray(x[name][0],dtype=np.float32)


def clip(i,keys):
    if i is None:return "unknown"
    for hi in keys:
        if i<=hi:return f"up_to_{hi}"
    return f"over_{keys[-1]}"


def tags(x,row):
    r=x["root"]
    return ("all",r["room"],"root/"+r["category"],
            "action/"+row["kind"]+"/"+str(row["event"] or "none"),
            "fee/"+clip(row["paid"] if "paid" in row else (
                row["current_energy"]-row["payment_energy"] if row["payment_energy"] is not None else None),(0,1,2)),
            "remaining_energy/"+clip(row["payment_energy"],(0,1,2)),
            "hand/"+clip(row["current_hand"],(3,5,7)),
            "draw_request/"+clip(row["draw_request"],(0,1,3)),
            "draw_law/"+row["code"])


def by_class(cache):
    ans=defaultdict(list)
    for k,item in cache.items():
        ans[k]=dict(abs=quant(item["abs"]),rr=quant(item["rr"]),rd=quant(item["rd"]),
                   rr_order=None if not item["rr_order"] else mean(item["rr_order"]),
                   rd_order=None if not item["rd_order"] else mean(item["rd_order"]))
    return dict(ans)


def policy_out(row, folded, chosen, base="F"):
    t=row["root"]
    cand=np.asarray(folded[chosen][1],dtype=bool)
    prev=np.asarray(folded[base][1],dtype=bool)
    return dict(seed=t["seed"],room=t["room"],category=t["category"],id=t["id"],move=chosen!=base,
        chosen=chosen,reference=base,gain=float((ph(folded,chosen)-ph(folded,base)).mean()),
        rescue=int(np.sum(cand&~prev)),added=int(np.sum(~cand&prev)),
        potion=float((np.asarray(folded[chosen][2])-np.asarray(folded[base][2])).mean()))


def summary(rows):
    if not rows:return dict(n=0,change=0,gain=None,ci=None,rescue=0,added=0)
    agg,ci=cluster_interval(rows)
    return dict(n=len(rows),worlds=len({z["seed"] for z in rows}),gain=agg,ci=ci,
                change=sum(z["move"] for z in rows),rescue=sum(z["rescue"] for z in rows),added=sum(z["added"] for z in rows),
                potion=mean(z["potion"] for z in rows))


def measure(records,predictions,foldname):
    cells=defaultdict(lambda:defaultdict(list))
    choices=defaultdict(list)
    proposed={}
    for x,y in zip(records,predictions,strict=True):
        assert set(y)==set(x["actions"])
        root=x["root"]
        folded=x["folds"][foldname]
        design=x["folds"]["primary"]
        for a,v in y.items():
            lbl=ph(folded,a).mean()
            for k in tags(x,x["detail"][a]): cells[k]["abs"].append(v-lbl)
        def pair(a,b,v,mode):
            lived=ph(folded,a)-ph(folded,b)
            primary=ph(design,a)-ph(design,b)
            truth=float(lived.mean())
            extra=[]
            if abs(primary.mean())<=2:extra.append("near_2HP")
            if primary.std(ddof=1)>=6:extra.append("high_noise")
            for k in (*tags(x,x["detail"][a]),*extra):
                cells[k][mode].append(v-truth)
                if truth:cells[k][mode+"_order"].append((v>0)==(truth>0))
        rr=len(y)>1
        if rr:
            winner=max(y,key=y.get)
            out=policy_out(x,folded,winner)
            for group in ("RR","RR/"+root["room"],"RR/root/"+root["category"]):choices[group].append(out)
            if root["room"] in ("Elite","Boss"):choices["RR/Hard"].append(out)
            if not x["det"]:choices["RR/no_D"].append(out)
            select_by_mc=max(y,key=lambda a:ph(design,a).mean())
            choices["RR/primary_MC_selector"].append(policy_out(x,folded,select_by_mc))
            for a,b in combinations(y,2):pair(a,b,y[a]-y[b],"rr")
        for a,v in y.items():
            for d,c in x["det"].items():pair(a,d,v-c,"rd")
        if "DR" in y:
            side=x.get("same_action")
            if side:
                winner="DR" if y["DR"]>y[side] else side
                choices["same_action_delayed"].append(policy_out(x,folded,winner,side))
                delta=ph(folded,"DR")-ph(folded,side)
                cells["same_action_delayed"]["rr"].append(y["DR"]-y[side]-float(delta.mean()))
            for k in y:
                if k.startswith("R"):
                    v="DR" if y["DR"]>y[k] else k
                    choices["one_immediate_vs_delay"].append(policy_out(x,folded,v,k))
                    break
        if x["top"] is not None and root["category"]=="B" and root["full_candidates"]>=2:
            d=x["top"]
            score=x["det"][d]-y["F"]
            proposed[root["id"]]=float(score)
            for threshold in (0,1,2):
                candidate=d if score>threshold else "F"
                res=policy_out(x,folded,candidate)
                choices[f"gate/{threshold}"].append(res)
                choices[f"gate/{threshold}/{root['room']}"].append(res)
    sums={k:summary(v) for k,v in choices.items()}
    return dict(errors=by_class(cells),policies=sums,paired=choices,gate_prediction=proposed)
