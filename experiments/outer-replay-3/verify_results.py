"""Portable checks of the committed evidence. Only the Python standard library is needed."""
import sys
import hashlib
import json
import gzip
from collections import defaultdict
from pathlib import Path
from rp_features3 import digest,metrics,structure
from rp_select3 import stable,blind,promote,PASSES
from rp_summary3 import world,fold,aggregate
from rp_learning3 import panel,stages,lineage,branch

HERE=Path(__file__).resolve().parent
OUT=HERE/"results"


def fetch(name):
    src=OUT/name
    return json.loads(gzip.decompress(src.read_bytes()) if src.suffix==".gz" else src.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stream(tag,seed,k):
    raw=f"RP2/v1/{tag}/{seed}/{k}/"
    def column(s):
        return int.from_bytes(hashlib.sha256((raw+s).encode()).digest()[:8],"little")
    return column("engine"),column("conditional")%2100000000+12345


def registry(plan):
    keys=[]
    pool=plan["pool"]
    assert len(pool)==12 and not plan["warm"] and plan["cap"]==1680
    assert [set(a) for a in plan["arms"]]==[set("AHRC" if i%3==0 else "AHR") for i in range(12)]
    assert all(len({x[col] for x in pool})==12 for col in ("canon","low32","seed","master"))
    for s in pool:
        for phase,n in (("search",1024),("qualify",4),("screen",16),("confirm",48),("stages",12),("diagnostic",64)):
            keys.extend(stream("rp3-"+phase+"-main",s["seed"],i) for i in range(n))
    assert all(len(set(row))==len(keys) for row in zip(*keys))
    assert not {x["seed"] for x in pool}&{k[1] for k in keys}
    assert digest(keys)==plan["details"]["registry"]


def condition(t,d,phase):
    assert t["who"]=="O96-SF8" and t["origin"]==d["file"] and t["before"]==d["state"]
    assert t["seed"]==d["seed"] and t["tag"]==phase and t["cut"]==d["cut"]
    assert (int(t["key"]),t["actor"])==stream(phase,t["seed"],t["index"])
    assert t["actor"]!=t["seed"] and len(t["ref"]["sha256"])==64
    assert len(t["bouts"])==1+int(t["bouts"][0]["mark"]["won"])==len(t["moves"])
    assert all(move.startswith("Move {") for _,move in t["moves"])
    for k in "bc":
        assert t["profile"].get(k+"_samples",0)>=t["profile"].get(k+"_verified",0)


def owner(data,plan,tag):
    evidence=data["proof"]
    rows=data["rows"]
    meta=data["meta"]
    assert len(rows)==len(meta["receipts"])==evidence["tree"]["verified"]+evidence["tree"].get("unresolved",0)
    seen=defaultdict(list)
    count=0
    end=0
    for i,d in enumerate(rows):
        assert d["index"]==i and d["arm"]==meta["method"] and d["seed"]==meta["seed"]
        assert d["cpu"]-end==d["tree"]>=0 and d["inside"]==(d["cpu"]<=plan["cap"])
        end=d["end"]
        assert end>=d["cpu"]
        if d.get("marks"):
            assert d["status"] in ("Death","Victory")
            assert d["full_features"]==digest(d["public"]) and d["mechanism"]==structure(d["public"])
            assert "seed" not in d["public"] and "rng" not in d["public"]
        f=d.get("feedback")
        if meta["method"]=="R" and i:
            assert f and f["known"]==len(seen) and f["batches"]==count
            assert f["changed_parent"]==(d["origin"]!=f["masked"]["origin"])
            assert f["changed"]==(f["changed_parent"] or d["selected"]["id"]!=f["masked"]["id"])
            if "owner" in f:
                k=f["owner"]
                assert k==d["origin"]<i and f["feedback"]==metrics(seen[k])
                assert f["conditional_keys"]==[v["index"] for v in seen[k]]
        else:
            assert not f
        q=d["assay"]
        if q:
            assert d["inside"] and d["arm"]=="R" and len(q["rows"])==2 and q["owner"]<=i
            batch=seen[q["owner"]]
            assert q["before"]==metrics(batch)
            for t in q["rows"]:
                condition(t,rows[q["owner"]],"rp3-search-"+tag)
                assert t["index"]<1024
                batch.append(t)
            assert len(batch)<=10 and q["after"]==metrics(batch)
            count+=1
    assert meta["spent"]>=end and evidence["feedback"].get("verified",0)==2*count
    if meta["method"]=="A":
        assert len(rows)==1
    return world(data,plan)


def chain(name,tag,owners):
    group=fetch(f"chains/{name}.json.gz")
    for phase,contents in group["folds"].items():
        plan=group["plans"][phase]
        assert plan["fold"]=="rp3-"+phase+"-"+tag
        count=0
        for label,items in contents.items():
            assert {v["key"] for v in plan["subjects"][label]}==set(items)
            for key,trial in items.items():
                spec=trial["entry"]
                assert spec in plan["subjects"][label] and spec["key"]==key
                entry=owners[f'{spec["owner"]}-{spec["seed"]}']["rows"][spec["index"]]
                assert entry["inside"] and spec["state"]==entry["state"]
                assert [t["index"] for t in trial["rows"]]==list(range(plan["n"]))
                assert metrics(trial["rows"])==trial["metrics"]
                for t in trial["rows"]:
                    condition(t,entry,plan["fold"])
                    count+=1
        assert count==group["audit"]["proof"][phase+".json.gz"].get("verified",0)
    return group


def study(tag,full):
    info=fetch(tag+"/study.json")
    plan=info["plan"]
    if tag=="main":
        registry(plan)
    for k,d in plan["source"].items():
        assert sha(HERE/k)==d
    assert plan["identity"]=="O96-SF8" and plan["tag"]==tag
    assert info["source"]==info["witness"]["source"]
    roster=[f'{v["arm"]}-{v["seed"]}' for v in plan["assign"]]
    owners={k:fetch(f"{tag}/owners/{k}.json.gz") for k in roster}
    assert [v["source"] for v in owners.values()]==info["done"]["files"]
    wins={d["file"]["sha256"] for v in owners.values() for d in v["rows"] if d["status"]=="Victory"}
    assert wins=={v["immutable"]["sha256"] for v in info["cold"]}
    assert all(t["status"]=="Victory" and t["identity"]=="O96-SF8" for t in info["cold"])
    phases=["first","second"] if tag=="main" else ["all"]
    tests={}
    qualify={}
    for p in phases:
        cohort=chain(tag+"-"+p,tag,owners)
        assert cohort["cohort"]["selector"]==sha(HERE/"rp_select3.py")
        for key,item in cohort["cohort"]["entries"].items():
            assert key not in tests and item["origin"]==owners[key]["source"]
            tests[key]=cohort["folds"]
            chosen=[x["index"] for x in blind(owners[key]["rows"],plan["cap"])]
            assert chosen==[v["index"] for v in item["candidates"]]
            for phase,n,limit in PASSES:
                if phase!="qualify":
                    chosen=promote(scores,limit)
                assert [x["index"] for x in cohort["plans"][phase]["subjects"][key]]==chosen
                assert cohort["plans"][phase]["n"]==n
                scores={x["entry"]["index"]:x["metrics"] for x in tests[key][phase][key].values()}
            qualify[key]=tests[key]["qualify"][key]
    results=[]
    assert set(roster)==set(tests)
    for key in roster:
        x=owner(owners[key],plan,tag)
        x["readout"]=fold(key,tests[key])
        assert bool(x["first"])==bool(x["readout"])
        results.append(x)
    assert fetch(tag+"/worlds.json.gz")==results
    assert fetch(tag+"/report.json")==aggregate(results)
    if full:
        assert panel(owners)==fetch(f"learning/{tag}-supervision.json.gz")
        other=[chain("stages-"+tag+"-"+p,tag,owners) for p in phases]
        assert stages(other)==fetch(f"learning/{tag}-growth.json.gz")
        if tag=="main":
            assert lineage([chain("descent-main-"+p,tag,owners) for p in phases],owners)==fetch("learning/lineage.json")
            follow=chain("candidate-main",tag,owners)
            assert follow["plans"]["diagnostic"]["n"]==64
            assert {v["entry"]["index"] for u in follow["folds"]["diagnostic"].values() for v in u.values()}=={9,28,70,75,214}
            from rp_transfer3 import panel as transfer
            assert transfer(owners,qualify)==fetch("learning/transfer.json.gz")
        if tag=="pilotA":
            assert branch(chain("branch-pilotA",tag,owners))==fetch("learning/branch.json")
        if tag=="neighbors":
            winners=chain("witness-neighbors",tag,owners)
            contrast=chain("contrast-neighbors",tag,owners)
            pair=contrast["folds"]["contrast"]["H-1813772708"]
            assert {t["entry"]["index"] for t in pair.values()}=={88,113}
            assert contrast["plans"]["contrast"]["n"]==96
            extra=chain("history-neighbors",tag,owners)["folds"]["contrast"]["H-1813772708"]
            assert {v["entry"]["index"] for v in extra.values()}=={24,73,103}
            assert len({tuple((t["key"],t["actor"]) for t in v["rows"]) for v in (pair|extra).values()})==1
            from rp_case3 import compare
            assert compare(owners,cohort,winners,contrast)==fetch("learning/failed-child.json.gz")
            shop=fetch("learning/shop-branch.json")
            for role,i in [("parent",73),("child",88)]:
                origin=owners["H-1813772708"]["rows"][i]
                assert shop[role]["original"]==origin["file"] and shop[role]["entrance"]==origin["entrance"]
            assert shop["cut"]==owners["H-1813772708"]["rows"][88]["prefix"]
            assert [v["floor"] for v in shop["child"]["fights"] if v["room"]=="Elite"]==[37,42]
            for key,spec in winners["cohort"]["entries"].items():
                ids=[d["index"] for d in owners[key]["rows"] if d["inside"] and d["status"]=="Victory"]
                assert ids[:3]==spec["winners"] and winners["plans"]["witness"]["n"]==16
    print(tag,len(owners),"owners",sum(d["n"] for d in results),"in cap",len(wins),"cold",flush=True)


def final():
    manifest=fetch("manifest.json")
    assert manifest=={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob("*") if p.is_file() and p.name!="manifest.json"}
    assert fetch("engineering/code.json")=={p.name:sha(p) for p in HERE.glob("*.py")}
    assert fetch("engineering/start.json")["contract"]==sha(HERE.parents[1]/"docs/outer-replay-3-contract.md")
    checks=fetch("engineering/checks/pilot/passed.json")["controls"]
    assert checks[0]["trace"]==checks[2]["trace"]!=checks[1]["trace"]
    assert len({v["mechanism"] for v in fetch("engineering/checks/features.json")["variants"]})==4
    budget=fetch("resources.json")
    from rp_cost3 import report
    assert report(OUT,lambda p:fetch(p),budget["jobs"])==fetch("costs.json")
    assert budget["ac"] and budget["active_after"]==budget["forced"]==0 and budget["minimum_free"]>110_000_000_000
    assert budget["cpu"]==sum(t["cpu"] for t in budget["jobs"])
    assert not any(t["deadline_fired"] for t in budget["jobs"])
    print(len(manifest),"files verified",len(budget["jobs"]),"jobs",round(budget["cpu"],2),"CPU seconds")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    standalone=len(sys.argv)==1
    for tag in (["pilotA","neighbors","main"] if standalone else sys.argv[1:]):
        study(tag,standalone)
    if standalone:
        final()
