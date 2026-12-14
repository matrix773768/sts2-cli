"""Separate on-policy exposure from fixed-policy readout, always per physical cohort."""
from resume_job import *
from collections import Counter
from time import sleep
from audit3 import compare
import ast


def cohort(arm,g):
    if arm=="M":
        c=read(EARLY/f"checkpoints/M{g}.json")
        root=HISTORY if g==1 else EARLY
        name="train-B1" if g==1 else f"mask-{g}"
        old=read(HISTORY/f"audit/{name}.json.gz") if g==1 else read(EARLY/f"analysis/{name}.json.gz")["rows"]
    else:
        c=read(JOB/f"checkpoints/{arm}{g}.json")
        name=("weak" if arm=="W" else "free")+str(g)
        root=JOB
        while not (JOB/f"analysis/{name}.json.gz").exists():
            active()
            sleep(15)
        old=read(JOB/f"analysis/{name}.json.gz")["rows"]
    folder=root/"panels"/name
    report=read(folder/"result.json")
    plan=read(open_pin(report["plan"]))
    assert c["generation"]==g and c["updates"]==192
    expected=read(EARLY/"models/M0.json")["checkpoint"] if g==1 else read(root/f"checkpoints/{arm}{g-1}.json")["checkpoint"]
    assert c["parent"]==expected
    model=read(open_pin(plan["spec"]["model"]))
    assert model["checkpoint"]==expected and model["alpha"]=={"M":.3,"W":.1,"X":0.}[arm]
    assert plan["seeds"]==list(range(4310100000+(g-1)*10000,4310100000+(g-1)*10000+768))
    open_pin(c["checkpoint"])
    rows=[]
    changes=0
    if arm=="M" and g==1:
        for r in old:
            m=r["metrics"]
            rows.append([r["seed"],[m["clear1"],m.get("reach2",0),m["clear2"]] if r["resolved"] else None])
            if r["resolved"]:
                changes+=r["overrides"]
    else:
        for s,r in old:
            rows.append([s,r[:3] if r else None])
            if r:
                changes+=r[14]
    assert [s for s,_ in rows]==plan["seeds"]
    count=Counter()
    for k,values in c["baseline"]["strata"].items():
        a,kind=ast.literal_eval(k)
        count[str(a)]+=values["n"]
    assert sum(count.values())==c["decisions"]
    act1,reach2,wins=map(sum,zip(*(t for s,t in rows if t is not None)))
    assert wins==report["status"].get("Boss2Clear",0)
    return dict(name=arm+str(g),panel=name,attempts=768,rows=rows,n=report["effective"],status=report["status"],
        act1=act1,reach2=reach2,wins=wins,changes=changes,decisions=c["decisions"],by_act=dict(count),
        entropy=c["baseline"]["entropy"],kl=c["epochs"][-1]["kl"],checkpoint=c["checkpoint"],
        parent=c["parent"],experience=c["experience"],updates=c["updates"])


def main():
    results={}
    contrasts={}
    for g in (1,2,3):
        for arm in "MWX":
            r=cohort(arm,g)
            results[r["name"]]=r
            if arm!="M":
                contrasts[arm+str(g)]=compare(results[f"M{g}"],r)
    totals={}
    for arm in "MWX":
        group=[v for k,v in results.items() if k.startswith(arm)]
        totals[arm]={k:sum(v[k] for v in group) for k in ("attempts","n","act1","reach2","wins","changes","decisions","updates")}
        totals[arm]["second_act_decisions"]=sum(v["by_act"]["2"] for v in group)
        print(arm,totals[arm])
    for r in results.values():
        r.pop("rows")
    fixed(JOB/"training.json",dict(cohorts=results,totals=totals,paired=contrasts))


if __name__=="__main__":
    while not (JOB/"checkpoints/X3.json").exists():
        active()
        sleep(30)
    main()
