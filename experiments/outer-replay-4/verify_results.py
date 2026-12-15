"""Read-only portable checks for RP4. Standard library alone, no GPU, native worker or old assets."""
import csv
import gzip
import json
import hashlib
from pathlib import Path
from collections import Counter
from statistics import fmean
from math import isclose

HERE=Path(__file__).resolve().parent
OUT=HERE/"results"


def read(p):
    p=OUT/p
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def rank(items,n):
    def order(v):
        m=v["metrics"]
        return m["p12"],m["z12"],m["p1"],m["z1"],m["carry"],-v["entry"]["index"]
    return [v["entry"]["index"] for v in sorted(items,key=order,reverse=True)[:n]]


def verify_chains():
    tests=0
    for path in sorted((OUT/"chains").glob("*.json.gz")):
        name=path.name.split(".")[0]
        panel=read(path)
        for phase,items in panel["folds"].items():
            plan=panel["plans"][phase]
            n=0
            for owner,table in items.items():
                assert sorted(table)==sorted(t["key"] for t in plan["subjects"][owner])
                for key,v in table.items():
                    m=v["metrics"]
                    rows=v["rows"]
                    entry=v["entry"]
                    assert len(rows)==plan["n"]==m["n"]
                    n+=len(rows)
                    for i,r in enumerate(rows):
                        assert r["index"]==i and r["origin"]==entry["ref"] and r["before"]==entry["state"]
                        assert r["tag"]==plan["fold"] and r["seed"]==entry["seed"] and r["who"]=="O96-SF8"
                        domain=f'RP2/v1/{r["tag"]}/{r["seed"]}/{i}/'
                        def stream(kind):
                            return int.from_bytes(hashlib.sha256((domain+kind).encode()).digest()[:8],"little")
                        assert str(stream("engine"))==r["key"] and stream("conditional")%2100000000+12345==r["actor"]
                        assert len(r["bouts"])==1+int(r["bouts"][0]["mark"]["won"])
                        assert r["win"]==(len(r["bouts"])==2 and r["bouts"][-1]["mark"]["won"])
                    assert sum(r["win"] for r in rows)==m["wins"] and m["p12"]==m["wins"]/len(rows)
                    assert sum(len(r["bouts"])==2 for r in rows)==m["first"] and m["p1"]==m["first"]/len(rows)
                    assert isclose(fmean(r["bouts"][0]["mark"]["z"] for r in rows),m["z1"])
                    assert isclose(sum(r["bouts"][1]["mark"]["z"] for r in rows if len(r["bouts"])==2)/len(rows),m["z12"])
            proof=panel["audit"]["proof"][phase+".json.gz"]
            assert n==proof.get("verified",0)
            tests+=n
        if name=="endpoint":
            assert list(panel["folds"])==["qualify"] and panel["ledger"]["status"]=="incomplete_time_limit"
        if name in ("main","fixed","branch"):
            if name=="fixed":
                roster=read("fixed/rosters.json")
            phases=[("discover","refresh",1)] if name=="branch" else [("qualify","screen",2),("screen","confirm",1)]
            for f,g,limit in phases:
                for k,t in panel["folds"][f].items():
                    lookup={v["entry"]["index"]:v for v in t.values()}
                    if name=="fixed":
                        for arm,ids in roster[f][k].items():
                            assert rank([lookup[i] for i in ids],limit)==roster[g][k][arm]
                    else:
                        assert sorted(rank(t.values(),limit))==sorted(q["entry"]["index"] for q in panel["folds"][g][k].values())
    return tests


def verify_search(tag):
    cfg=read(tag+"/study.json")
    panel=read("chains/"+tag+".json.gz")
    spec=cfg["plan"]
    assert spec["identity"]=="O96-SF8" and spec["cap"]=={"main":1680,"branch":168}[tag]
    assert all(sha(HERE/n)==v for n,v in spec["source"].items())
    cold={(t["arm"],t["seed"],t["index"]):t["immutable"] for t in cfg["cold"]}
    data=read(tag+"/worlds.json.gz")
    assert len(data)==len(spec["assign"])==2*len(spec["pool"])
    for world in data:
        k=f'{world["arm"]}-{world["seed"]}'
        t=read(tag+"/owners/"+k+".json.gz")
        assert t["source"]==panel["cohort"]["entries"][k]["origin"]
        assert t["meta"]["reason"] in ("budget","exhausted")
        spent=0
        for i,v in enumerate(t["rows"]):
            assert v["index"]==i and v["tree"]==v["end"]-spent and v["inside"]==(v["end"]<=spec["cap"])
            assert v["arm"]==world["arm"] and v["seed"]==world["seed"]
            assert v["origin"] is None or 0<=v["origin"]<i
            if v["status"]=="Victory":
                assert cold.pop((world["arm"],world["seed"],i))==v["file"]
            if v["advice"]:
                q=v["advice"]
                assert v["arm"]=="M" and all(0<=j<i and t["rows"][j]["score"] for j,_,_ in q["alternatives"])
                if q["changed"]:
                    assert q["prior"]>=5 and q["draw"]<.15 and v["origin"]==q["proposed"]!=q["masked"]["origin"]
            if tag=="branch" and i:
                assert v["prefix"]>spec["details"]["anchors"][str(world["seed"])]["step"]
            spent=v["end"]
        assert world["n"]==sum(v["inside"] for v in t["rows"])
        assert world["technical"]==sum(v["inside"] and v["status"] not in ("Death","Victory") for v in t["rows"])
        if tag=="main":
            summary=world["readout"]
            confirm=panel["folds"]["confirm"][k]
            assert bool(confirm)==bool(summary)
            if summary:
                k0,v=next(iter(confirm.items()))
                assert v["metrics"]==summary["confirm"]
                assert summary["stable"]==int(v["metrics"]["wins"]>=5 and panel["folds"]["screen"][k][k0]["metrics"]["wins"]>=1)
    assert not cold
    return data


def check():
    if not __debug__:
        raise ValueError("run without -O")
    ledger=read("manifest.json")
    assert ledger=={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob("*") if p.is_file() and p.name!="manifest.json"}
    assert read("engineering/code.json")=={p.name:sha(p) for p in HERE.glob("*.py")}
    assert sha(HERE.parents[1]/"docs/outer-replay-4-contract.md")==read("engineering/start.json")["contract"]
    r=read("resources.json")
    assert r["active_after"]==r["forced"]==0 and r["minimum_free"]>110e9 and r["ac"]
    assert isclose(sum(t["cpu"] for t in r["jobs"]),read("costs.json")["total"])
    assert all(t["active_after"]==0 for t in r["jobs"])
    model=read("learning/result.json.gz")
    assert len(model["keys"])==603 and len(model["outputs"])==128
    assert all(d["seed"] not in d["donors"] for d in model["folds"].values())
    assert sum(v["full"]["pairs"] for v in model["report"]["worlds"].values())==143
    assert read("chains/omission.json.gz")["cohort"]["audit"]["totals"]["miss"]==188
    assert len(read("mechanism/openings.json.gz")["rows"])==96
    assert len(read("branch/directions.json.gz")["shadow"]["predictions"])==11
    tests=verify_chains()
    verify_search("branch")
    main=verify_search("main")
    assert set(t["seed"] for t in main).isdisjoint(model["folds"]["None"]["donors"])
    assert len({t["seed"] for t in main})==8
    for arm in "HM":
        g=read("main/report.json")["groups"][arm]
        items=[v for v in main if v["arm"]==arm]
        assert len(items)==8
        for k in ("p1","p12","z12"):
            assert isclose(g["delivery"][k],fmean(v["readout"]["confirm"][k] if v["readout"] else 0 for v in items))
        assert g["readout"]["stable"]==sum(t["readout"]["stable"] for t in items if t["readout"])
    print("PASS",len(ledger),"files",tests,"chains",len(main),"main owners")


if __name__=="__main__":
    check()
