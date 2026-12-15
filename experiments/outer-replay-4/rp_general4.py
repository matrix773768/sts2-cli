"""Post hoc read-only diagnostics for the truly unseen worlds, with the qualifying slates held fixed."""
from domain4 import *
from rp_vector4 import Estimator,vector
from rp_roster4 import diagnostic
from rp_summary3 import interval,mean
from rp_publish3 import write,pub
from collections import Counter


def run():
    cfg=read(pub.OUT/"main/study.json")["plan"]
    net=Estimator(read(open_pin(cfg["weights"])))
    qual=read(pub.OUT/"chains/main.json.gz")["folds"]["qualify"]
    report={}
    for owner,slots in qual.items():
        rows=read(pub.OUT/("main/owners/"+owner+".json.gz"))["rows"]
        stats={}
        indexes={}
        pool={}
        for v in slots.values():
            i=v["entry"]["index"]
            row=rows[i]
            assert v["entry"]["ref"]==row["file"]
            r,b=vector(row)
            scores={k:float(net.forward(r,b,k)[0]) for k in ("small","full")}
            if row["arm"]=="M":
                assert abs(scores["full"]-row["score"]["z1"])<1e-10
            indexes[str(i)]=scores
            pool[i]=v["metrics"]
        for key in ("full","small"):
            stats[key]=diagnostic(pool,indexes,key)
        affected={}
        for d in rows:
            if not d["inside"]:
                continue
            direct=bool(d["advice"] and d["advice"]["changed"])
            affected[d["index"]]=direct or (d["origin"] is not None and affected[d["origin"]])
        touched=[rows[i] for i in affected if affected[i]]
        changes=[d for d in touched if d["advice"]["changed"]]
        report[owner]=dict(predictions=indexes,stats=stats,touched=len(touched),
            touched_reach=sum(bool(x.get("marks")) for x in touched),
            touched_last=sum(len(x.get("marks",[]))==2 for x in touched),
            touched_slate=sum(affected[i] for i in pool),
            act=dict(Counter(str(x["back"][0]) for x in changes)),
            direction=dict(Counter(x["back"][2] for x in changes)))
    means={}
    for field in ("mae","top","rank"):
        scores={}
        for key in ("full","small"):
            worlds={}
            for name,value in report.items():
                result=value["stats"][key]
                if result and result[field] is not None:
                    worlds.setdefault(name[2:],[]).append(result[field])
            scores[key]={s:mean(v) for s,v in worlds.items()}
        a,b=scores.values()
        assert set(a)==set(b)
        means[field]=dict(full=mean(a.values()),small=mean(b.values()),matched=interval([a[s]-b[s] for s in a]))
    write("main/fresh.json",dict(means=means,owners=report,
          caution="Post hoc, blind qualification nominees only. Ancestry is via chosen origin only, not causal."))
    print(means)


if __name__=="__main__":
    check()
    run()
