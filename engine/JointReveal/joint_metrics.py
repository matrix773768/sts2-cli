"""Same-root C/R ability on fixed public menus and original conditional labels."""
from collections import defaultdict
from itertools import combinations

import numpy as np
import torch

from general_metrics import measure, ph, policy_out, quant, summary
from joint_objectives import predictions,prepared


@torch.inference_mode()
def predict(model,features,records,width=128):
    c,r=prepared(records)
    device=features["table"].device
    pair=[]
    for start in range(0,len(records),width):
        sl=slice(start,start+width)
        w_c,w_r=predictions(model,features,c.subset(sl).to(device),r.subset(sl).to(device))
        for row,a,b in zip(records[sl],w_c.cpu().tolist(),w_r.cpu().tolist(),strict=True):
            pair.append(dict(c=dict(zip(row["c_actions"],a[:len(row["c_actions"])],strict=True)),
                             r=dict(zip(row["actions"],b[:len(row["actions"])],strict=True))))
    return pair


def order(c,row):
    """Native candidate order and dead-terminal exclusion inside the retained slate."""
    names=sorted(c,key=lambda key:int(key[1:]))
    allowed=[n for n in names if not row["c_actions"][n]["terminal"] or row["c_actions"][n]["hp"]>0]
    return max(allowed or names,key=c.get) if names else None


def metrics(records,estimates,phase):
    rows,pred=[],[]
    actual_c=defaultdict(list)
    by_c=defaultdict(list)
    direction=defaultdict(list)
    policies=defaultdict(list)
    for x,y in zip(records,estimates,strict=True):
        assert set(x["actions"])==set(y["r"]) and set(x["c_actions"])==set(y["c"])
        fold=x["folds"][phase]
        design=x["folds"]["primary"]
        room=x["root"]["room"]
        for d,v in y["c"].items():
            if not x["c_actions"][d]["terminal"]:
                for g in ("all",room,x["kind"]):
                    actual_c[g].append(v-float(ph(fold,d).mean()))
            else:
                assert float(ph(fold,d).mean())==v==x["c_actions"][d]["hp"]
        if not y["r"]:continue
        limited=order(y["c"],x)
        rows.append(dict(x,det=y["c"],top=limited))
        pred.append(y["r"])
        for a,b in combinations(y["c"],2):
            truth=float((ph(fold,a)-ph(fold,b)).mean())
            primary=float((ph(design,a)-ph(design,b)).mean())
            difference=y["c"][a]-y["c"][b]
            tags=["all",room]
            if abs(primary)<=2:tags.append("near_2HP")
            for g in tags:
                by_c[g].append(difference-truth)
                if truth:direction[g].append((difference>0)==(truth>0))
        if len(y["c"])>1:
            base=x["top"] or order(x["det"],x)
            policies["CC_vs_JB"].append(policy_out(x,fold,limited,base))
        if limited is not None:
            scores=dict(y["r"])
            scores[limited]=y["c"][limited]
            chosen=max(scores,key=scores.get)
            policies["all_CR_vs_F"].append(policy_out(x,fold,chosen,"F"))
            policies["all_CR_vs_C"].append(policy_out(x,fold,chosen,limited))
    standard=measure(rows,pred,phase) if rows else {"errors":{},"policies":{},"paired":{}}
    return dict(c_abs={k:quant(v) for k,v in actual_c.items()},
                cc={k:dict(quant(v),order=float(np.mean(direction[k])) if direction[k] else None) for k,v in by_c.items()},
                r_and_cr=standard, joint={k:summary(v) for k,v in policies.items()}, paired_joint=policies)


def hp_baseline(records):
    return [dict(r={k:a["source_hp"] for k,a in r["detail"].items()},c={n:r["det"][n] for n in r["c_actions"]})
            for r in records]
