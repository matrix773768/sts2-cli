"""Standalone aggregate checks. Does not open engine assets or run any game."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
from collections import Counter,defaultdict
import rp_tables as stats
import rp_eval

HERE=Path(__file__).resolve().parent
ROOT=HERE/"results"


def read(name):
    p=ROOT/name
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def match(name,rows):
    with open(ROOT/name,encoding="utf-8",newline="") as f:
        actual=list(csv.DictReader(f))
    assert len(actual)==len(rows),name
    for i,(a,r) in enumerate(zip(actual,rows)):
        assert set(a)==set(r),name
        for k,v in r.items():
            if isinstance(v,dict):
                import ast
                assert ast.literal_eval(a[k])==v,(name,i,k)
            else:
                assert a[k]==("" if v is None else str(v)),(name,i,k,a[k],v)


def search(tag):
    rows=read(tag+"/groups.json.gz")
    config=read(tag+"/plan.json")
    seeds={r["seed"] for r in config["pool"]}
    assert len(seeds)==len(config["pool"])
    assert {(r["seed"],r["arm"]) for r in rows}=={(s,a) for a in "ACH" for s in seeds}
    assert config["identity"]=="O96-SF8"
    cold=read(tag+"/cold.json")
    hits=set()
    for g in rows:
        last=0
        for i,t in enumerate(g["rows"]):
            assert t["index"]==i and t["cpu"]-last==t["increment"]>=0
            assert t["inside"]==(t["cpu"]<=config["cap"])
            if t.get("origin") is not None:
                assert 0<=t["origin"]<i
            last=t["cpu"]
            if t["status"]=="Victory":
                assert len(t["marks"])==2 and all(x["won"] for x in t["marks"])
                hits.add(t["file"]["sha256"])
    assert hits=={w["immutable"]["sha256"] for w in cold}
    report=stats.curve(rows,config["points"])
    match(tag+"/curve.csv",report["summary"])
    match(tag+"/worlds.csv",report["worlds"])
    assert report["paired"]==read(tag+"/paired.json")
    print(tag,len(seeds),"worlds",len(hits),"cold")
    return rows


def episode():
    cases=read("engineering/pairs.json.gz")["items"]
    match("engineering/regression.csv",stats.regression(cases))
    for t in cases:
        a,b=t["pair"]
        if t["case"]["case"]=="stall":
            assert a["code"]=="Truncated" and b["fights"][0]["won"] and len(b["recovery"])==1
            f=b["fights"][0]
            assert f["hp"]==f["after"][0] and f["n"]<100
        else:
            assert a["trace"]==b["trace"] and a["fights"]==b["fights"]
    keys={}
    hp=[]
    for file in sorted((ROOT/"chains").glob("*.json.gz")):
        obj=read(file.relative_to(ROOT))
        hp.extend(stats.entry_audit(obj))
        expected=sum(n for tag,n in obj["plan"]["folds"])*len(obj["plan"]["settings"])
        assert len(obj["rows"])==expected
        for t in obj["rows"]:
            b=t["bouts"]
            assert len(b)==1+int(b[0]["mark"]["won"])
            assert t["win"]==(len(b)==2 and b[-1]["mark"]["won"])
            address=t["tag"],t["seed"],t["index"]
            assert keys.setdefault(address,(t["key"],t["actor"]))==(t["key"],t["actor"])
        assert stats.sequential(obj["rows"])==obj["summary"]
        if obj["summary"]:
            match(file.relative_to(ROOT).as_posix().replace(".json.gz",".csv"),obj["summary"])
    match("chains/combat-hp.csv",hp)
    assert len(set(v[0] for v in keys.values()))==len(keys)
    assert stats.resource_effect(read("chains/resources.json.gz")["rows"])==read("chains/cost_effect.json")
    selection=read("credit/selected.json")
    assert rp_eval.credit(selection,read("chains/credit.json.gz")["rows"],read("shuffle/verify.json.gz")["rows"])==read("credit/comparison.json")
    grouped=defaultdict(list)
    for s in selection["table"]:
        assert s["basic"]==(s["chain"]+.10*8*s["z_conditional"])/8
        assert s["bonus"]==s["basic"]+.35*(s["shuffle"]+.10*8*s["z_shuffle"])/8
        grouped[s["seed"]].append(s)
    for entry in selection["winners"]:
        data=grouped[entry["seed"]]
        for arm in ("z","basic","bonus"):
            assert entry[arm]==max(data,key=lambda t:(t[arm],t["z"],-t["rank"]))["key"]
    print("chain draws",len(keys),"selection",len(grouped))


def growth():
    test=read("growth/external.json.gz")["rows"]
    train=read("growth/historical.json.gz")
    assert {t["seed"] for t in test}.isdisjoint(t["seed"] for t in train)
    assert {u for t in test for u in t["keys"]}.isdisjoint(u for t in train for u in t["keys"])
    for t in test+train:
        assert abs(sum(t["ys"])/len(t["ys"])-t["y"])<1.e-10
    out=rp_eval.evaluate(test)
    assert read("growth/deltas.json.gz")==out
    match("growth/metrics.csv",out["metrics"])
    print("point targets",len(train),len(test))


def census(groups):
    expected=Counter(t["file"]["sha256"] for g in groups for t in g["rows"]
                     if t["status"] in ("Death","Victory") and len(t.get("marks",[]))==2)
    checks=read("census/ledger.json.gz")["records"]
    actual=Counter()
    dose=read("census/plan.json")
    candidate=defaultdict(list)
    holdout=set()
    keys={}
    for entry in checks:
        t=entry["item"]
        assert t["wins"]==sum(x["win"] for x in entry["rows"])
        if t["fold"]=="trial":
            actual[t["ref"]["sha256"]]+=1
            assert len(entry["rows"])==dose["screen"]
            if t["status"]=="Death" and t["wins"] and t["inside"]:
                candidate[t["seed"]].append(t)
        else:
            holdout.add(t["key"])
            assert len(entry["rows"])==dose["confirmation"]
        for row in entry["rows"]:
            assert row["origin"]==t["ref"] and row["actor"]==t["seed"]
            assert keys.setdefault((t["seed"],t["fold"],row["index"]),row["key"])==row["key"]
    assert actual==expected
    panel=read("chains/all-arrivals.json.gz")
    assert Counter(q["ref"]["sha256"] for q in panel["plan"]["settings"])==expected
    assert Counter(t["origin"]["sha256"] for t in panel["rows"])==Counter({k:8*v for k,v in expected.items()})
    assert all(t["n"]==8 for t in panel["summary"])
    match("census/chains.csv",stats.arrivals(panel))
    match("census/combat.csv",stats.arrivals(panel,True))
    pool=[t for t in panel["plan"]["settings"] if t["original"]=="Death" and t["inside"]]
    rep=read("chains/per-world.json.gz")
    assert rep["plan"]["settings"]==[min((t for t in pool if t["seed"]==seed),key=lambda t:(-t["hp"],t["key"]))
        for seed in sorted({t["seed"] for t in pool})]
    assert rep["plan"]["folds"]==[["per-world-screen",16],["per-world-verify",48]]
    assert len(set(keys.values()))==len(keys)
    assert holdout=={max(data,key=lambda t:(t["wins"],t["mean"],-t["index"],t["arm"]))["key"] for data in candidate.values()}
    print("all last",sum(actual.values()),"confirmed",len(holdout))


def family():
    led=read("credit/family.json.gz")
    trials=read("credit/family-shuffles.json.gz")
    assert len(led["rows"])==25
    from itertools import combinations
    for i,j in combinations(range(3),2):
        assert len({(q["code"][i],q["code"][j]) for q in led["rows"]})==16
    matched={}
    for t in led["rows"]:
        entries=[x for x in trials if x["candidate"]==t["key"]]
        if len(t["marks"])==2:
            assert len(entries)==4 and sum(x["win"] for x in entries)==t["wins"]
        else:
            assert not entries
        assert bool(t["cold"])==(t["status"]=="Victory")
    ready=set()
    for tag in ("family","contrast","rest"):
        for t in read("shuffle/"+tag+".json.gz")["rows"]:
            assert matched.setdefault(t["index"],t["key"])==t["key"]
            ready.add(t["candidate"])
    assert len(matched)==24
    assert {v["key"] for v in led["rows"] if len(v["marks"])==2}==ready
    grid=list(csv.DictReader((ROOT/"credit/family-paired.csv").read_text().splitlines()))
    assert {v["key"] for v in grid}==ready
    chain_sets={tag:read("chains/"+tag+".json.gz")["rows"] for tag in ("family","contrast","rest","hits")}
    for x in grid:
        k=x["key"]
        values=[r for tag in ("family","contrast","rest") for r in
                read("shuffle/"+tag+".json.gz")["rows"] if r["candidate"]==k]
        assert len(values)==24 and sum(t["win"] for t in values)==int(x["independent"])
        for name,n in (("family-screen",16),("family-verify",48)):
            checks=[r for tag in ("family","contrast","rest","hits") for r in chain_sets[tag] if
                   r["candidate"]==k and r["tag"]==name]
            assert len(checks)==(16 if n==16 else int(x["confirmed"]))
            if checks:
                assert sum(r["win"] for r in checks)==int(x["chain"+str(n)])
    more=read("chains/remaining.json.gz")
    assert {s["key"] for s in more["plan"]["settings"]}=={x["key"] for x in grid if not int(x["confirmed"])}
    rows=[row for block in chain_sets.values() for row in block]+more["rows"]
    for key in ready:
        group=[t for t in rows if t["candidate"]==key]
        assert len(group)==64 and len({t["before"] for t in group})==1
        assert all(t["origin"]==next(u["ref"] for u in led["rows"] if u["key"]==key) for t in group)
    match("credit/family-full.csv",stats.final_family(grid,rows))
    prior=read("shuffle/prior.json.gz")
    assert len(prior["rows"])==4*len(prior["plan"]["settings"])
    assert all(x["n"]==4 for x in prior["summary"])
    old=read("census/history.json.gz")
    assert Counter(x["ref"]["sha256"] for x in old["records"] if x["phase"]=="worlds")==Counter(
        t["ref"]["sha256"] for t in prior["plan"]["settings"])
    print("neighborhood",len(trials),"prior",len(prior["rows"]))


def main():
    files=read("manifest.json")
    assert files=={p.relative_to(ROOT).as_posix():digest(p) for p in ROOT.rglob("*") if p.is_file() and p.name!="manifest.json"}
    assert read("source/files.json")=={p.name:digest(p) for p in HERE.glob("*.py")}
    r=read("resources.json")
    assert r["active_after"]==0 and r["ac"] and r["minimum_free"]>=130*10**9 and sum(r["assets_before_close"].values())<30*10**9
    assert all(j["active_after"]==0 for j in r["jobs"])
    assert r["stop"]<=r["deadline"]
    audits=read("engineering/extra_checks.json.gz")
    assert all(q["covered"]==q["total"]==q["totals"].get("verified",0)+q["totals"].get("technical",0)
               for q in audits)
    assert all(q["totals"].get(k+"_verified",0)<=q["totals"].get(k+"_samples",0)
               for q in audits for k in "bc")
    searches=search("pilot")
    rows=search("paired")
    for tag,groups in (("pilot",searches),("paired",rows)):
        assert {(q["seed"],q["arm"],q["total"]) for q in audits if q["tag"]==tag}=={
            (g["seed"],g["arm"],len(g["rows"])) for g in groups}
    episode()
    growth()
    census(rows)
    family()
    print(len(files),"hashed artifacts. OK")


if __name__=="__main__":
    main()
