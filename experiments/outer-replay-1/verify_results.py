"""Offline arithmetic, joins and local file fingerprints. Never starts the game engine."""
import csv
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys
from rp_marks import check
from rp_segments import screen,segments
from rp_findings import report,diagnose,test_model,growth,pursue,validation


HERE=Path(__file__).resolve().parent
BASE=HERE/"results"


def get(name):
    path=BASE/name
    reader=gzip.open if path.suffix==".gz" else open
    with reader(path,"rt",encoding="utf8") as f:
        return json.load(f)


def as_json(value):
    return json.loads(json.dumps(value))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_search():
    data=get("search/groups.json.gz")
    registry=get("source/roster.json")
    supplement=get("source/additional.json")
    expected={(a,s["seed"]) for a,n in registry["arms"].items() for s in registry["pool"][:n]}
    expected.update(("L",s["seed"]) for s in supplement["pool"])
    assert len(expected)==len(data)==48
    reference={}
    for g in data:
        arm,seed=g["arm"],g["seed"]
        expected.remove((arm,seed))
        assert g["cap"]==(480 if arm=="L" else 840)
        elapsed=0
        for i,t in enumerate(g["rows"]):
            assert (t["index"],t["seed"],t["arm"])==(i,seed,arm)
            assert t["cpu"]-elapsed==t["increment"] and t["increment"]>=0
            elapsed=t["cpu"]
            assert t["inside"]==(elapsed<=g["cap"])
            if not i:
                assert not t["prefix"]
                assert reference.setdefault(seed,t["trace"])==t["trace"]
            if t["status"] not in ("Death","Victory"):
                assert not t.get("marks")
                continue
            assert [m["boss"] for m in t["marks"]]==[3,4][:len(t["marks"])]
            for m in t["marks"]:
                assert 0<=m["z"]<=1 and (m["z"]==1)==m["won"]
            if len(t["marks"])==2:
                assert t["marks"][0]["won"]
            if t["status"]=="Victory":
                assert t["stages"]==[1,2,3,4] and t["marks"][1]["won"]
        assert g["cpu"]>=elapsed
    result=report(data)
    assert as_json(result)==get("search/comparison.json")
    assert as_json(diagnose(data))==get("search/diagnostics.json")
    model=get("search/model.json")
    assert not set(model["fit"]["seeds"])&set(reference)
    assert as_json(test_model(data,model["means"]))==model["test"]
    with (BASE/"search/worlds.csv").open(encoding="utf8",newline="") as f:
        table=list(csv.DictReader(f))
    assert table==[{k:"" if v is None else str(v) for k,v in t.items()} for t in result["worlds"]]
    for k,v in result["aggregate"].items():
        print(k,v["worlds"],v["clear2"],v["reach3"],v["beat3"],v["victory"])


def verify_diagnostics():
    old=get("diagnostics/conditions.json.gz")
    for t in ("hot","companion"):
        assert validation(old[t]["rows"])==old[t]["summary"]
    checks=get("diagnostics/followup.json.gz")
    assert validation(checks["third"]["data"]["rows"])==checks["third"]["summary"]
    fourth=get("diagnostics/fourth.json.gz")
    assert validation(fourth["data"]["rows"])==fourth["summary"]
    belt=checks["belt"]["data"]["results"]
    for r in belt:
        if r["reason"]=="paired":
            assert len(r["runs"])==8
            for i in range(0,8,2):
                l,h=r["runs"][i:i+2]
                assert (l["side"],h["side"])==("before","after")
                for k in ("enemy","key","actor","assigned","index"):
                    assert l["stats"][k]==h["stats"][k]
    waves=get("diagnostics/stages.json.gz")
    assert {k:growth(v["groups"]) for k,v in waves.items()}==get("diagnostics/changes.json")
    for f in get("diagnostics/overrun.json.gz")["data"]:
        for x in f["examples"]:
            assert x["phase"]=="Rewards" and x["hp"]==f["cap"]
            assert x["row"]["score"]>x["row"]["win_score"]==x["hp"]
    first=get("diagnostics/win1.json.gz")["items"][0]["frames"]
    count=Counter()
    for t in first:
        if t["card"] and t["card"]["kind"]=="Uppercut":
            count[t["stage"]]+=1
            if t["after"] and t["after"][3]:
                for k in ("Weak","Vulnerable"):
                    count[k]+=max(0,dict(t["after"][3][0]["powers"]).get(k,0)-
                                  dict(t["enemies"][0]["powers"]).get(k,0))
    assert count==Counter({3:4,4:4,"Weak":10,"Vulnerable":10})
    print("Uppercut",dict(count))


def verify_witnesses():
    data=get("witnesses/branches.json.gz")
    assert as_json({k:pursue(d["rows"]) for k,d in data.items()})==get("witnesses/summary.json")
    wins=get("witnesses/paths.json.gz")
    hits={t["trace"]:t["ref"] for h in data.values() for t in h["rows"] if t["status"]=="Victory"}
    assert set(wins)==set(hits)
    assert len(wins)==len(get("witnesses/victories.json"))
    for trace,r in wins.items():
        q=r["evidence"]
        assert trace==q["trace"] and r["origin"]["source"]==hits[trace] and q["status"]=="Victory"
        assert q["fights"]==len(r["fights"]) and all(v["win"] for v in r["fights"])
        assert len(r["decisions"])+sum(x["count"] for x in r["fights"])==q["steps"]
        assert [x["boss"] for x in r["fights"] if x["boss"]]==[1,2,3,4]
        assert [x["boss"] for x in r["marks"]]==[3,4] and all(m["won"] for m in r["marks"])
        print("cold",q["seed"],q["steps"],q["fights"],q["bosses"][-1][2])


def main():
    if not __debug__:
        raise RuntimeError("Assertions are required")
    check()
    verify_search()
    verify_diagnostics()
    if "--panel" in sys.argv:
        return
    verify_witnesses()
    if "--preview" in sys.argv:
        return
    stage_rows=list(segments(get("diagnostics/stages.json.gz")))
    with (BASE/"diagnostics/segments.csv").open(encoding="utf8",newline="") as f:
        assert list(csv.DictReader(f))==[{k:str(v) for k,v in t.items()} for t in stage_rows]
    assert screen(stage_rows)==get("diagnostics/screen.json")
    resources=get("resources.json")
    assert resources["active_after"]==0 and all(j["active_after"]==0 for j in resources["jobs"])
    assert resources["minimum_free"]>150_000_000_000 and resources["ac"]
    for name,digest in get("source/files.json").items():
        assert sha(HERE/name)==digest,name
    hashes=get("manifest.json")
    assert hashes=={p.relative_to(BASE).as_posix():sha(p) for p in BASE.rglob("*")
                    if p.is_file() and p.name!="manifest.json"}
    print("verified",len(hashes),len(resources["jobs"]))


if __name__=="__main__":
    main()
