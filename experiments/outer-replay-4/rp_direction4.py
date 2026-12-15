"""Small-data shadow diagnostics. Model targets are refreshed descendants only. No feedback to H."""
from domain4 import *
from rp_audit3 import put,pin
from rp_vector4 import Estimator
from rp_features3 import mean,digest
from rp_summary3 import interval
from collections import Counter
import numpy as np

KEYS=("z1","p1","z12","p12")
ARMS="XY"


def resource(x):
    return [x["hp"]/100,x["cap"]/100,x["hp"]/x["cap"],x["gold"]/250,len(x["relics"])/20,
            len(x["potions"])/3,len(x["cards"])/30,sum(v["level"] for v in x["cards"])/10,
            float(x["tail"] or x["fairy"])]


def flags(value,n):
    a=[0.]*n
    if value:
        a[int(digest(value),16)%n]=1.
    return a


def direction(anchor,visible):
    # No post-choice state, identifiers, choice index or historical outcome.
    r=resource(anchor["public"])
    x=[anchor["floor"]/45,anchor["opportunities"]/6]+r
    a=flags(visible["role"],16)+flags(visible.get("card"),16)+[float(visible["base"])]
    return a+[c*z for c in a for z in [x[0],r[2],r[3]]]


def potential(anchor,post):
    return resource(post["post"])+[anchor["floor"]/45]+flags(post["phase"],16)


def regression(x,y,test,bias=True):
    x=np.array(x)
    y=np.array(y)
    mu=x.mean(axis=0) if bias else 0.
    avg=y.mean() if bias else 0.
    a=x-mu
    # A fixed prior, no hyperparameter search. Solve the smaller dual system.
    alpha=np.linalg.solve(a@a.T+4*np.eye(len(y)),y-avg)
    return float((np.array(test)-mu)@a.T@alpha+avg)


def fit_worlds(worlds):
    kept={k:v for k,v in worlds.items() if not v["case"] and all(v[g]["selected"] for g in ARMS)}
    out={}
    for seed,row in kept.items():
        donors=[t for k,t in kept.items() if k!=seed]
        assert len(donors)>=2
        def diff(r,fn):
            return fn(r["Y"])-fn(r["X"])
        def vec(v):
            return np.array(v["q"])
        post=[t[a] for t in donors for a in ARMS]
        px=[v["p"] for v in post]
        qx=[diff(r,vec) for r in donors]
        rec={}
        for goal in ("z1","z12"):
            target=lambda v:v["selected"][goal]
            py=[target(v) for v in post]
            qy=[diff(t,target) for t in donors]
            pp={a:float(np.clip(regression(px,py,row[a]["p"]),0,1)) for a in ARMS}
            qp=regression(qx,qy,diff(row,vec),False)
            vscore=[row[a]["initial_score"] for a in ARMS]
            predicted=dict(P=pp["Y"]-pp["X"],Q=qp,H=-1.,
                           V=vscore[1]-vscore[0] if None not in vscore else None,random=0.)
            actual=diff(row,target)
            methods={}
            for name,sign in predicted.items():
                if sign is None:
                    continue
                w=.5 if abs(sign)<1e-12 else float(sign>0)
                methods[name]=dict(d=sign,pick_y=w,value=target(row["X"])+w*actual,
                        correct=(w if actual>0 else 1-w) if abs(actual)>1e-12 else None)
            rec[goal]=dict(actual=actual,methods=methods,p=pp,mae=mean(abs(pp[a]-target(row[a])) for a in ARMS),
                     mean_error=mean(abs(mean(py)-target(row[a])) for a in ARMS))
        out[seed]=rec
    groups={}
    for goal in ("z1","z12"):
        tasks=[x[goal] for x in out.values()]
        measures={}
        for k in ("H","V","P","Q","random"):
            eligible=[t["methods"] for t in tasks if k in t["methods"]]
            measures[k]=dict(n=len(eligible),value=mean(r[k]["value"] for r in eligible),
                rank=mean(r[k]["correct"] for r in eligible if r[k]["correct"] is not None),
                vs_H=interval([r[k]["value"]-r["H"]["value"] for r in eligible]),
                vs_random=interval([r[k]["value"]-r["random"]["value"] for r in eligible]))
        groups[goal]=dict(mae=mean(x["mae"] for x in tasks),mean_error=mean(x["mean_error"] for x in tasks),
                          measures=measures)
    return dict(predictions=out,groups=groups)


def run():
    cfg=read(JOB/"study/branch/plan.json")
    anchors=cfg["details"]["anchors"]
    paths=read(JOB/"mechanism/paths.json.gz")["entries"]
    tested=read(JOB/"chain/branch/refresh.json.gz")
    immediate=read(JOB/"chain/direct/refresh.json.gz")
    direct=read(JOB/"chain/direct/cohort.json")["entries"]
    discover=read(JOB/"chain/branch/discover.json.gz")
    out={}
    for seed,anchor in anchors.items():
        check()
        base,=tested["H-"+seed].values()
        rec=dict(case=anchor["case"],parent=base["metrics"],group=anchor["selection"]["group"],
                 kind=anchor["kind"],floor=anchor["floor"])
        estimator=Estimator(read(JOB/("models/fold-"+("None" if anchor["case"] else seed)+".json.gz")))
        for arm in ARMS:
            key=arm+"-"+seed
            t=read(JOB/("audit/branch/"+key+".json.gz"))
            cfg0=t["meta"]
            x=t["rows"][0]
            r=[d for d in t["rows"] if d["inside"]]
            status=direct[key]["status"]
            use=list(tested[key].values())
            assert len(use)<=1
            item=use[0] if use else None
            chosen=item["metrics"] if item else None
            head=item if status=="shared" else next(iter(immediate[key].values()),None)
            assert bool(head)==bool(x.get("marks"))
            for v in (item,head):
                if v:
                    assert [(q["key"],q["actor"]) for q in v["rows"]]==[(q["key"],q["actor"]) for q in base["rows"]]
            meta=paths[key]["initial"]
            first=estimator.score(x)["z1"] if head else None
            row=dict(cap=cfg0["cap"],cost=cfg0["spent"],reason=cfg0["reason"],n=len(r),
                     tech=sum(d["status"] not in ("Death","Victory") for d in r),
                     reached=sum(bool(d.get("marks")) for d in r),n2=sum(len(d.get("marks",[]))==2 for d in r),
                     wins=sum(d["status"]=="Victory" for d in r),
                     immediate=head["metrics"] if head else None,selected=chosen,
                     initial_score=first,p=potential(anchor,meta),q=direction(anchor,meta["choice"]),
                     choice=meta["choice"],base=meta["choice"]["base"],first_index=None)
            if chosen:
                idx=item["entry"]["index"]
                row.update(first_index=idx,cpu_found=r[idx]["cpu"],discovery=discover[key][item["entry"]["key"]]["metrics"],
                    original=r[idx]["status"],vs_parent={k:chosen[k]-rec["parent"][k] for k in KEYS},
                    vs_initial={k:chosen[k]-head["metrics"][k] for k in KEYS} if head else None)
            rec[arm]=row
        out[seed]=rec
    groups={}
    for name,rows in [("general",[t for t in out.values() if not t["case"]]),
                      ("full_budget",[t for t in out.values() if not t["case"] and
                                    all(t[g]["reason"]=="budget" for g in ARMS)])]:
        summary={}
        for arm in ARMS:
            x=[t[arm] for t in rows]
            cpu=sum(t["cost"] for t in x)
            z=dict(n=len(x),miss=sum(not t["selected"] for t in x),cost=cpu,exhausted=sum(t["reason"]=="exhausted" for t in x),
                attempts=sum(t["n"] for t in x),reach=sum(t["reached"] for t in x),technical=sum(t["tech"] for t in x),
                initial_miss=sum(not t["immediate"] for t in x),same=sum(t["first_index"]==0 for t in x),
                jump=sum(t["vs_parent"]["z1"]>=.2 for t in x if t["selected"]),
                jump_forward=sum(t["vs_initial"]["z1"]>=.2 for t in x if t.get("vs_initial")),
                total={k:sum(t["selected"][k] for t in x if t["selected"]) for k in ("first","wins","n")})
            for k in ("vs_parent","vs_initial"):
                z[k]={g:interval([t[k][g] for t in x if t.get(k)]) for g in KEYS}
            z["z1_per_core_h"]=sum(t["vs_parent"]["z1"] for t in x if t["selected"])*3600/cpu
            summary[arm]=z
        summary["Y-X"]={k:interval([(t["Y"]["selected"] or {}).get(k,0)-(t["X"]["selected"] or {}).get(k,0)
                           for t in rows]) for k in KEYS}
        groups[name]=summary
    print(put(JOB/"mechanism/directions.json.gz",dict(worlds=out,groups=groups,shadow=fit_worlds(out),
        sources=[pin(JOB/k) for k in ("mechanism/paths.json.gz","chain/direct/complete.json","chain/branch/complete.json")],
        code=sha(HERE/"rp_direction4.py"))),flush=True)


if __name__=="__main__":
    check()
    run()
