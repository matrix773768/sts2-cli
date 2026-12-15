"""Standard library checks of the local aggregate release. Does not run the game or inspect unopened worlds."""
from csv import DictReader
from hashlib import sha256
from pathlib import Path
from sys import argv
from rp_report import read,summarize
from rp_worlds import partitions

ROOT=Path(__file__).resolve().parent/"results"
if not __debug__:
    raise RuntimeError("Checks require Python without -O")


def check_external(ref,base):
    f=base/ref["path"]
    assert f.resolve().is_relative_to(base.resolve()) and f.stat().st_size==ref["bytes"]
    assert sha256(f.read_bytes()).hexdigest()==ref["sha256"],f


def check(name,base):
    p=ROOT/name
    dataset=read(p/"records.json.gz")
    cfg=dataset["config"]
    # The engineering frontier predates native refusal handling. Its original
    # script fingerprints are kept with the plan, not the final scored sources.
    if name!="frontier":
        for file,digest in cfg["code"].items():
            assert sha256((ROOT.parent/file).read_bytes()).hexdigest()==digest,file
    if "split" in cfg:
        assert [x["seed"] for x in partitions()[cfg["split"]]]==cfg["seeds"]
    report=summarize(dataset)
    assert report==read(p/"report.json")
    csv=list(DictReader((p/"worlds.csv").read_text(encoding="utf8").splitlines()))
    assert len(csv)==len(dataset["groups"])
    for a,b in zip(report["worlds"],csv,strict=True):
        assert {k:str(v) if v is not None else "" for k,v in a.items()}==b
    for g in dataset["groups"]:
        cap=cfg["budget"][g["arm"]]
        cpu=expansions=0
        for i,r in enumerate(g["rows"]):
            assert r["index"]==i and cpu<=r["cpu"] and expansions<=r["expansions"]
            cpu,expansions=r["cpu"],r["expansions"]
            assert r["inside"]==(cpu<=cap["cpu"] and expansions<=cap["expansions"])
            if r["status"]=="NativeCRejected":
                assert "tape" not in r
                continue
            assert r["stages"]==list(range(1,len(r["stages"])+1))
            assert r["status"]!="Victory" or (r["stages"]==[1,2,3,4] and i+1==len(g["rows"]))
            if g["arm"] in ("A","C","D"):
                assert not r["oracle"]["branches"]
            if g["arm"] in ("A","C"):
                assert "tests" not in r
            if "tests" in r:
                assert len(r["tests"])==4 and len(set(x[0] for x in r["tests"]))==4
                assert abs(sum(t[2]/t[-1] for t in r["tests"])/4-r["test"]["ability"])<1e-10
    paths=read(p/"paths.json.gz")
    assert paths["panel"]==dataset["manifest"]
    expected_cutoffs={(g["arm"],g["seed"],r["index"]) for g in dataset["groups"]
                      for r in g["rows"] if r["status"]=="Truncated"}
    assert expected_cutoffs=={(c["arm"],c["seed"],c["trial"]) for c in paths["cases"] if c["status"]=="Truncated"}
    proved={(r["seed"],r["arm"]) for r in paths["cases"] if r["status"]=="Victory" and r["inside"]}
    assert proved=={(r["seed"],r["arm"]) for r in report["worlds"] if r["solved"]}
    if base:
        for ref in read(p/"sources.json").values():
            check_external(ref,base)
        check_external(paths["panel"],base)
        source=read(base/paths["panel"]["path"])["plan"]
        check_external(source,base)
        assert read(base/source["path"])==cfg
        for ref in (cfg["backend"],cfg.get("partition")):
            if ref:
                check_external(ref,base)
        for case in paths["cases"]:
            check_external(case["verified"],base)
            check_external(case["initial"],base)
        # This also covers physical packages referenced from a revalidated earlier batch.
        for group in dataset["groups"]:
            if group["summary"] is None:
                assert group["finish"]=="not_started" and not group["rows"]
                continue
            check_external(group["summary"],base)
            summary=read(base/group["summary"]["path"])
            for ref,row in zip(summary["receipts"],group["rows"],strict=True):
                check_external(ref,base)
                file=read(base/ref["path"])["file"]
                assert file["sha256"]==row["digest"]
                check_external(file,base)
    print(name,len(dataset["groups"]),"rows",sum(r["attempts"] for r in report["worlds"]),"attempts",len(proved),"solved arms")


def main(base=None):
    files=read(ROOT/"manifest.json")
    for rel,sig in files.items():
        assert sha256((ROOT/rel).read_bytes()).hexdigest()==sig,rel
    eng=ROOT/"engineering"
    assert read(eng/"partitions.json")["groups"]==partitions()
    for tag in ("s01","s03"):
        proof=read(eng/"smoke"/tag/"passed.json")
        assert len(proof["negative"])==6
        legacy,a,control,b,again=proof["runs"]
        assert legacy[1]=="Boss2Clear" and a[:5]==again[:5]==control[:5] and b[2]!=a[2]
    for tag in ("dose1","dose3"):
        dose=read(eng/"dose"/tag/"result.json")
        assert set(dose["tests"])=={"key","quote","tape"}
        assert len(dose["labels"])==12*len(dose["comparisons"])
        for start,comparison in enumerate(dose["comparisons"]):
            cases=dose["labels"][12*start:12*start+12]
            assert [v["exit"]-w["exit"] for v,w in zip(cases[1::2],cases[::2])]==comparison["deltas"]
    late=read(eng/"hp-control.json")
    plan=late["settings"]
    cases=late["summary"]["rows"]
    assert len(cases)==len(plan["roots"])
    observed=read(ROOT/"development4/records.json.gz")["groups"]
    targets=[]
    for g in observed:
        if g["arm"]=="A":
            continue
        eligible=[r for r in g["rows"] if r["inside"] and r["status"] in ("Victory","Death")
                  and any(f[0]==3 for f in r["fights_detail"])]
        if eligible:
            targets.append((g["seed"],g["arm"],eligible[0]["index"]))
    assert targets==[(r["seed"],r["arm"],r["index"]) for r in cases]
    for row in cases:
        assert len(row["pairs"])==plan["draws"]
        for i,pair in enumerate(row["pairs"]):
            assert len(pair)==(1 if row["hp"]==row["max"] else 2)
            assert pair[0]["assigned"]==row["hp"] and pair[-1]["assigned"]==row["max"]
            assert len({(t["key"],t["actor"]) for t in pair})==1
            for t in pair:
                assert t["index"]==i and t["enemy"]==row["enemy"] and t["fold"]==plan["fold"]
                if base:
                    check_external(t["raw"],base)
                    body=read(base/t["raw"]["path"])
                    assert body["proof"]["verified"] and body["label"]=={k:v for k,v in t.items() if k!="raw"}
    if base:
        for ref in (late["ref"],late["summary"]["plan"],plan["source"]):
            check_external(ref,base)
    if (eng/"gate.json").exists():
        item=read(eng/"gate.json")
        group=item["summary"]["rows"]
        assert len(group)==2*len(item["settings"]["selection"])
        assert len({r["seed"] for r in group})*2==len(group)
        for old,new in zip(group[::2],group[1::2],strict=True):
            assert (old["limit"],new["limit"])==(96,384) and not old["win"]
            assert all(old[k]==new[k] for k in ("seed","arm","index","enemy","entry"))
        if base:
            for ref in [item["ref"],item["summary"]["plan"]]+[v["payload"] for v in group]:
                check_external(ref,base)
    for path in sorted(ROOT.glob("*/records.json.gz")):
        check(path.parent.name,base)
    if (ROOT/"learning/weights.json.gz").is_file():
        model=read(ROOT/"learning/weights.json.gz")
        dev={str(x["seed"]) for x in partitions()["development"]}
        assert set(model["counts"]).issubset(dev)
        assert sum(model["counts"].values())==model["builds"]
        def samples(panel,arms):
            data=read(ROOT/panel/"records.json.gz")
            examples={}
            for g in data["groups"]:
                if g["arm"] not in arms:
                    continue
                for r in g["rows"]:
                    if not r["inside"] or "tests" not in r:
                        continue
                    sample=r["training"]
                    assert sample["seed"]==g["seed"]
                    assert sample["labels"]=={t[0]:[t[2]/t[-1],float(t[3])] for t in r["tests"]}
                    assert examples.setdefault(sample["id"],sample)==sample
            return list(examples.values())
        train=samples("development4","DE")
        assert {str(r["seed"]) for r in train}==set(model["counts"])
        assert len(train)==model["builds"]
        if base:
            for ref in (model["source"],model["data"]):
                check_external(ref,base)
            assert read(base/model["data"]["path"])==train
        if (ROOT/"learning/evaluation.json").is_file():
            test=read(ROOT/"learning/evaluation.json")
            assert all(str(r["seed"]) not in dev for r in test["stats"])
            from rp_prediction import analyze
            diagnostic=analyze(read(ROOT/"holdout/records.json.gz"),model,test)
            assert diagnostic==read(ROOT/"learning/diagnostics.json")
            cfg=read(ROOT/"holdout/records.json.gz")["config"]
            assert cfg["model"]==test["weights"] and cfg["budget"]["L"]==cfg["budget"][cfg["parent"]]
            test_set=samples("holdout",[cfg["parent"]])
            assert len(test_set)==sum(v["builds"] for v in test["stats"])
            if base:
                for ref in (test["weights"],test["test"]):
                    check_external(ref,base)
                assert read(base/test["test"]["path"])==test_set
                assert read(base/test["weights"]["path"])==model
    health=read(ROOT/"resources.json")
    menu_path=ROOT/"learning/menus.json"
    if menu_path.is_file():
        evidence=read(menu_path)
        if base:
            check_external(evidence["source"],base)
            assert read(base/evidence["source"]["path"])==evidence["data"]
        hold=read(ROOT/"holdout/records.json.gz")
        assert evidence["data"]["model"]==hold["config"]["model"]
        assert evidence["data"]["source"]==read(ROOT/"holdout/sources.json")["results"]
        for g in evidence["data"]["groups"]:
            original=next(b for b in hold["groups"] if (g["arm"],g["seed"])==(b["arm"],b["seed"]))
            eligible=[t for t in original["rows"] if t["inside"] and t["status"] in ("Death","Victory")]
            assert len(g["changes"])==sum(t["reranked"] for t in eligible)
            assert sum(v.get("used",0) for v in g["counts"].values())==sum(t["retrieval"] for t in eligible)
    assert all(row["active_after"]==0 for row in health["jobs"])
    assert health["active_after"]==0 and health["backend_unchanged"]
    assert abs(sum(row["cpu"] for row in health["jobs"])-health["cpu"])<.001
    if base:
        closure=read(base/health["root"]/"closed.json")
        assert closure["files"]==files and closure["summary"]==health
        assert closure["manifest"]==sha256((ROOT/"manifest.json").read_bytes()).hexdigest()
        for ref in read(eng/"isolation.json")["rechecks"]:
            check_external(ref,base)
        for row in read(eng/"tactical.json")["rows"]:
            check_external(row["payload"],base)
        for row in health["jobs"]:
            for k in ("ref","log","code"):
                check_external(row[k],base)
    print("verified",len(files),"hashes,",len(health["jobs"]),"drained jobs")


if __name__=="__main__":
    main(Path(argv[1]) if len(argv)>1 else None)
