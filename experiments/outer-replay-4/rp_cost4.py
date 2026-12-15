"""Exclusive Job costs and nested operational counters. Never add the latter to Job totals."""
from domain4 import *
from rp_publish3 import pub,write,pack_chain
from rp_roster4 import cost
from collections import defaultdict,Counter


def totals(out,tasks):
    jobs=Counter()
    failures=[]
    for t in tasks:
        assert t["ac"] and t["free"]>FLOOR and not t["forced"] and t["active_after"]==0
        k=t["module"]+" "+" ".join(t["args"])
        jobs[k.strip()]+=t["cpu"]
        if t["exit"]:
            assert (t["module"],t["args"][0]) in {("rp_grow4","main"),("rp_hands4","1"),("rp_direct4","0"),("rp_end4","6")}
            failures.append(t["task"])
    chains={}
    seen={}
    collision={}
    for path in sorted((out/"chains").glob("*.json.gz")):
        name=path.name.split(".")[0]
        data=read(path)
        totals=Counter()
        for p,v in data["audit"]["proof"].items():
            totals.update(v)
        counts=cost(data["folds"])
        assert totals["verified"]==counts["n"] and totals["contests"]==counts["n"]+counts["first"]
        chains[name]=dict(physical=counts,proof=dict(totals))
        for phase,tables in data["folds"].items():
            for group in tables.values():
                for item in group.values():
                    for t in item["rows"]:
                        key=t["tag"],t["seed"],t["index"]
                        streams=t["key"],t["actor"]
                        assert seen.setdefault(key,streams)==streams
                        for k,z in enumerate(streams):
                            assert collision.setdefault((k,z),key)==key
    searches={}
    for tag in ("branch","main"):
        info=read(out/f"{tag}/study.json")
        owners=read(out/f"{tag}/worlds.json.gz")
        x={}
        for a in sorted({v["arm"] for v in owners}):
            rows=[v for v in owners if v["arm"]==a]
            tally=Counter()
            for v in rows:
                tally.update(v["proof"]["tree"])
            x[a]=dict(all=sum(t["spent"] for t in rows),inside=sum(t["n"] for t in rows),
                outside=sum(t["outside"] for t in rows),technical=sum(t["technical"] for t in rows),
                cold=sum(v["cost"] for v in info["cold"] if v["arm"]==a),proof=dict(tally))
        searches[tag]=x
    evals=read(out/"chains/main.json.gz")["folds"]
    main={}
    n=len(read(out/"main/study.json")["plan"]["pool"])
    for a,tag in [("H","main"),("M","main")]:
        if tag not in chains:
            continue
        g=searches["main"]["H" if a=="H" else "M"]
        data=evals if tag=="main" else read(out/"chains/endpoint.json.gz")["folds"]
        price=cost({k:{j:v for j,v in q.items() if j[0]==("H" if a=="H" else "M")} for k,q in data.items()})
        training=jobs["rp_fit4"] if a!="H" else 0.
        main[a]=dict(search=g["all"],training=training,per_world=training/n,cold_native=g["cold"],
            evaluation=price,operational=g["all"]+price["cpu"]+training+g["cold"])
    return dict(supervised=dict(jobs),exceptions=failures,total=sum(jobs.values()),gpu=0,
                chains=chains,search=searches,prices=main,condition_addresses=len(seen))


def seal():
    sealed()
    check()
    verify_backend()
    tasks=pub.resources()
    out=pub.OUT
    for folder in (JOB/"chain").iterdir():
        if not folder.is_dir() or folder.name=="workers":
            continue
        marker="cutoff.json" if folder.name=="endpoint" else "complete.json"
        assert (folder/marker).is_file() and (out/"chains"/(folder.name+".json.gz")).exists(),folder
    for name in ("branch","main","fixed"):
        assert (out/name/"report.json").exists()
    for group in ("main","branch"):
        assert (JOB/"study"/group/"done.json").is_file()
        assert (JOB/"witness"/group/"closed.json").is_file()
    assert not (JOB/"stop.json").exists()
    costs=totals(out,tasks)
    write("engineering/code.json",{p.name:sha(p) for p in sorted(HERE.glob("*.py"))})
    write("engineering/secondary.json",read(JOB/"secondary.json"))
    write("costs.json",costs)
    pub.close()
