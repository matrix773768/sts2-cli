"""Offline independent arithmetic check. Only Python standard library is required."""
import gzip
import json
import math
import sys
from hashlib import sha256
from pathlib import Path
from statistics import mean

HERE=Path(__file__).resolve().parent


def read(name):
    p=HERE/name
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())


def same(x,y):
    assert math.isclose(x,y,abs_tol=1e-12),(x,y)


def decision(scores,base):
    if max(scores)==scores[base]:
        return base
    return scores.index(max(scores))


def check(role,rows,freeze):
    refs=read(role+"-results.json")
    width=freeze["wide"]["holdout"] if role=="wide" else freeze["holdout"]
    orig=freeze["roles"][role]
    skipped={s for s,_ in refs["exclusions"]}
    assert [r["seed"] for r in rows]==[s for s in orig if s not in skipped]==[r["seed"] for r in refs["roots"]]
    paired=read(role+"-pairs.json.gz")
    index={(r["seed"],r["fold"],r["dose"]):r for r in paired}
    doses=[k for k in freeze["doses"] if k<=width]
    assert len(index)==len(paired)==len(rows)*len(doses)*2
    assert doses==[r["dose"] for r in refs["by_dose"]]
    for result in refs["by_dose"]:
        dose=result["dose"]
        diffs=[]
        uplifts=[]
        agrees=[]
        changed=[]
        totals=[]
        baselines=[]
        for r in rows:
            base=r["base"]
            assert base in (0,1) and len(r["wins"])==2
            votes=[]
            for f in range(2):
                select=r["wins"][f]
                payout=r["wins"][1-f]
                assert len(select)==len(r["choices"])
                assert all(len(w)==width and not set(w)-set("10") for w in select)
                scores=[w[:dose].count("1") for w in select]
                choice=decision(scores,base)
                votes.append(choice)
                binary=decision(scores[:2],base)
                ref=decision([w.count("1") for w in select],base)
                pair=index[r["seed"],f,dose]
                assert (pair["choice"],pair["pair_choice"],pair["ref"])==(choice,binary,ref)
                wins=[w.count("1")/width for w in payout]
                diffs.append(wins[choice]-wins[base])
                uplifts.append(wins[choice]-wins[binary])
                agrees.append(choice==ref)
                changed.append(choice!=base)
                totals.append(dose*len(scores))
                baselines.append(wins[base])
                same(diffs[-1],pair["gain"])
                same(uplifts[-1],pair["extra"])
            for f in range(2):
                assert index[r["seed"],f,dose]["same_other"]==int(votes[0]==votes[1])
        for a,b in [(mean(diffs),result["conditional"][0]),(mean(uplifts),result["extra_vs_pair"][0]),
                    (mean(agrees),result["same_max"]),(sum(changed),result["switched"]),
                    (mean(totals),result["full_cost"]),(mean(baselines),result["legacy"]),
                    (mean(baselines)+mean(diffs),result["search"]),
                    (1000*mean(diffs)/mean(totals),result["wins_per_1000_full"])]:
            same(a,b)
        if any(changed):
            same(sum(diffs)/sum(changed),result["switch_only"][0])
        else:
            assert result["switch_only"]==[None]*3
    count=sum(len(r["choices"])*2*width for r in rows)
    assert count==sum(b["costs"]["cases"] for b in refs["batches"])
    print(role,len(rows),"ancestors",len(paired),"decisions",count,"FULL")
    return count


def verify_assets(archive):
    assets=HERE.parents[2]/"sts2-assets"
    def verify(ref):
        path=assets/ref["path"]
        assert path.is_relative_to(assets/archive["root"]) and ".." not in path.parts
        assert path.stat().st_size==ref["bytes"] and sha256(path.read_bytes()).hexdigest()==ref["sha256"],path
        return path
    idx=read("external-index.json.gz")
    assert len(idx)==archive["index"]["count"]
    cases=set()
    total=0
    for ref in idx:
        path=verify(ref)
        if path.match("battles/*/lane-*.jsonl"):
            for line in path.read_bytes().splitlines():
                record=json.loads(line)["file"]
                assert record["path"] not in cases
                verify(record)
                cases.add(record["path"])
                total+=record["bytes"]
    assert len(cases)==archive["full"]["full_files"] and total==archive["full"]["full_bytes"]
    print(len(idx),"external assets and",len(cases),"proofs matched")


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    freeze=read("freeze.json")
    data=read("outcomes.json.gz")
    archive=read("archive.json")
    closed=read("closed.json")
    assert sha256((HERE/"archive.json").read_bytes().replace(b"\r\n",b"\n")).hexdigest()==closed["archive"]
    assert closed["full"]==archive["full"]["full_files"] and closed["index"]==archive["index"]
    assert not closed["active"] and not closed["promotion"] and not closed["training"]
    assert sum(len(r["rejected"]) for r in archive["rejected"])==archive["search_totals"]["b_rejected"]
    pilot=read("entry-results.json")["pilot"]
    record=read("frozen-time.json")["freeze"]
    assert sha256((HERE/"freeze.json").read_bytes()).hexdigest()==record["sha256"]
    assert record==read("key-audit.json")["freeze"]
    assert sha256((HERE/"external-index.json.gz").read_bytes()).hexdigest()==archive["index"]["sha256"]
    assert freeze["base"]==archive["base"] and freeze["policy"]==archive["policy"]
    assert {j["active_after"] for j in archive["jobs"]}=={0}
    assert all(not j["code"] for j in archive["jobs"] if j["stage"]=="campaign")
    ids=[r["seed"] for r in pilot]+[r["seed"] for rows in data.values() for r in rows]
    assert len(set(ids))==len(ids)==sum(archive["roots"].values())
    total=len(pilot)*2*4*2
    for role in ("dev","confirm","wide"):
        total+=check(role,data[role],freeze)
    assert total==archive["full"]["full_files"]==archive["search_totals"]["cases"]
    print("checked",len(ids),"ancestors",total,"FULL")
    if sys.argv[1:]==["--assets"]:
        assert (HERE.parents[2]/"sts2-assets"/archive["root"]/"closed.json").read_bytes()==(HERE/"closed.json").read_bytes()
        verify_assets(archive)


if __name__=="__main__":
    main()
