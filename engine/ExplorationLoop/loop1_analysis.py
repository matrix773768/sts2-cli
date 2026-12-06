"""Align ability curves and compare archived latest and best on physical battles."""
from collections import Counter
from itertools import combinations
from statistics import fmean
from time import time

import torch

from loop1_paths import ARMS,OUT,RAW,cutoff,open_pin,pin,read,save
from loop1_eval import key,partitions
from loop1_fit import diagnose,setup
from pipeline import p

METRICS=("wall","groups","routes","generation")


def curve(progress):
    curves={}
    charge=read(OUT/"formal-design.json")["shared_charge_seconds"]
    for arm,history in progress["points"].items():
        wall=charge
        group,route,produced=0,0,0
        curve=[]
        for point in history:
            train=point["training"]
            ev=point["evaluation"]["panels"]
            hard=ev["Hard"]["summary"]["Hard"]
            natural=ev["Natural"]["summary"]["Natural"]
            ordinary=ev["Natural"]["summary"]["Ordinary"]
            wall+=point["wall"]
            group+=sum(train["coverage"].values())
            route+=train["conditionals"]
            produced+=train["produced_conditionals"]
            curve.append(dict(generation=point["gen"],wall=wall,groups=group,routes=route,produced=produced,hard=hard,
                              natural=natural,ordinary=ordinary,elite=ev["Hard"]["summary"]["Elite"],
                              boss=ev["Hard"]["summary"]["Boss"],update=train["learning"]["updates"],
                              current_before=train["learning"]["before"]["summary"],
                              current_after=train["learning"]["after"]["summary"],
                              historical=train["learning"]["historical"]["summary"]))
        curves[arm]=curve
    return curves


def aligned(curves,arms):
    runs={a:curves[a] for a in arms if curves[a]}
    if len(runs)!=len(arms):return {}
    result={}
    for metric in METRICS:
        cap=min(r[-1][metric] for r in runs.values())
        pts={a:max((q for q in hist if q[metric]<=cap),key=lambda q:q[metric],default=None) for a,hist in runs.items()}
        result[metric]=dict(cap=cap,points={a:dict(gen=q["generation"],actual=q[metric],wall=q["wall"],
                                                 roots=q["groups"],routes=q["routes"],hard=q["hard"]["gain"],
                                                 ordinary=q["ordinary"]["gain"]) if q else None for a,q in pts.items()})
    return result


def battles(obj,panel):
    if obj.get("archived_frozen_baseline"):
        from shared_battle import original
        return original(panel)[1]
    refs=obj["result"]["panels"][panel]["files"]
    return {key(r):r for f in refs for r in read(open_pin(f))["rows"] if r["verified"]}


def head_to_head(final):
    results={}
    groups=final.get("results",{})
    for label in ("latest","best"):
        valid={a:p[label] for a,p in groups.items() if label in p}
        for left,right in combinations(valid,2):
            variant_a,variant_b=valid[left],valid[right]
            pool={}
            for panel in ("Hard","Natural"):
                b=battles(variant_b,panel)
                ra=battles(variant_a,panel)
                rows=list(r for k,r in ra.items() if k in b and "search" in r)
                if not rows:
                    # When the left is the archived base, use the directly
                    # evaluated right-vs-base summary and reverse orientation.
                    rr=[r for k,r in b.items() if k in ra and "search" in r]
                    pool[panel]=dict(direction=f"{right} minus {left}",summary=partitions(rr,ra,panel))
                else:pool[panel]=dict(direction=f"{left} minus {right}",summary=partitions(rows,b,panel))
            results[f"{label}/{left}/{right}"]=pool
    return results


def fixed_training(progress):
    run={}
    first_fix=progress["points"].get("FIX",[])
    first_loop=progress["points"].get("LOOP-L",[])
    if first_fix and first_loop:
        a=torch.load(open_pin(first_fix[0]["training"]["learning"]["weight"]),weights_only=False,map_location="cpu")
        b=torch.load(open_pin(first_loop[0]["training"]["learning"]["weight"]),weights_only=False,map_location="cpu")
        exact=all(torch.equal(x,b["model"][k]) for k,x in a["model"].items())
        run["matched_initial_weights"]=exact
        run["matched_initial_roots"]=first_fix[0]["training"]["selected"]==first_loop[0]["training"]["selected"]
    for arm,history in progress["points"].items():
        if not history:continue
        common=torch.load(open_pin(history[0]["training"]["features"]),weights_only=False,map_location="cpu")
        b=history[0]["training"]["learning"]["state_parent"]
        model=p.value().model
        checkpoints=[(0,b),*((q["gen"],q["training"]["learning"]["weight"]) for q in history)]
        for gen,ck in checkpoints:
            if time()+30>=cutoff("deadline"):break
            model.load_state_dict(torch.load(open_pin(ck),map_location="cpu",weights_only=False)["model"])
            run.setdefault(arm,{})[gen]=diagnose(model,common,"cpu")
    return run


def exploration(points):
    result={}
    for arm,history in points.items():
        by_mode={}
        for point in history:
            groups=torch.load(open_pin(point["training"]["features"]),weights_only=False,map_location="cpu")["groups"]
            for x in groups:
                a,b=x["y"]
                d=fmean(b)-fmean(a)
                total,values,gaps=by_mode.setdefault(x["mode"],(Counter(),[],[]))
                total.update(roots=1,redundant=x["redundant"],positive=d>0,tie=d==0,negative=d<0,
                             worse_by_four_or_more=d<=-4,better_by_four_or_more=d>=4)
                values.append(d)
                gaps.append(x["score_gap"])
        result[arm]={mode:dict(t,average_gain_HP=fmean(v),average_absolute_HP=fmean(abs(q) for q in v),
                              average_score_gap=fmean(g)) for mode,(t,v,g) in by_mode.items()}
    return result


def main():
    setup()
    progress=read(OUT/"generation-progress.json")
    final=read(OUT/"final.json") if (OUT/"final.json").exists() else {}
    curves=curve(progress)
    levels={"all":aligned(curves,tuple(ARMS)),"closed_effect":aligned(curves,("FIX","LOOP-L")),
            "roll_effect":aligned(curves,("LOOP-L","LOOP-H"))}
    initial_path=OUT/"initial-budget.json"
    initial={}
    if initial_path.exists():
        ref=read(initial_path)["ledgers"]["generation-progress"]
        c=curve(read(open_pin(ref)))
        initial=dict(curves=c,equal={"all":aligned(c,tuple(ARMS)),"closed_effect":aligned(c,("FIX","LOOP-L")),
                                     "roll_effect":aligned(c,("LOOP-L","LOOP-H"))})
    held=fixed_training(progress)
    output=dict(curves=curves,equal=levels,initial_budget=initial,full_pairing=head_to_head(final),fixed_training=held,
                exploration=exploration(progress["points"]),
                status=progress["failures"],formal=progress["formal"])
    save(OUT/"analysis.json",output)
    print("analysis", {a:len(r) for a,r in curves.items()},flush=True)


if __name__=="__main__":
    main()
