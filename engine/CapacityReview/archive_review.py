"""Verify paired outcomes, source identities and drained jobs before local publication."""
from argparse import ArgumentParser
from datetime import datetime
from collections import Counter
from hashlib import sha256
import re

from review_paths import ASSET,BASE,EXT,HERE,OUT,RAW,REPO,HISTORY,LOOP,read,receipt,save,sha,verify_asset
from guard import win

REPORT=REPO/"docs/m1-rep-17-capacity-review-results.md"
ROLES=("old-C","B40","supplement-old-C","supplement-B40","phase-old-C","phase-B40")


def local(path):
    data=path.read_bytes()
    return dict(path=path.relative_to(REPO).as_posix(),sha256=sha256(data.replace(b"\r\n",b"\n")).hexdigest())


def pins(value):
    if isinstance(value,list):
        for sub in value:
            yield from pins(sub)
    if isinstance(value,dict):
        if "path" in value and "sha256" in value:
            yield value
        for sub in value.values():
            yield from pins(sub)


def assert_cells():
    fixed=read(OUT/"fixed-menus.json")
    candidate=read(OUT/"candidate-proof.json")
    assert (fixed["models"],fixed["roots"],fixed["total_options"],candidate["total"])==(19,16,366,366)
    f=read(verify_asset(fixed["raw"]))
    assert sum(len(r["candidates"]) for r in f)==366
    assert all(len(r["models"])==19 if r["candidates"] else not r["models"] for r in f)
    assert all(m["deploy"] is None for r in f if not r["deployable"] for m in r["models"].values())
    assert all(len(m["scores"])==len(r["candidates"]) for r in f for m in r["models"].values())
    plays=read(OUT/"battles.json")
    assert len(plays)==95 and all(r["verified"] for r in plays)
    assert len({(x["case"],x["model"]) for x in plays})==95
    assert sum(r["verified"] for r in read(OUT/"loop-witness.json")["runs"].values())==3
    ec=read(OUT/"deployment-timing.json")
    assert ec["seeds"]==192 and all(sum(v["verified"] for v in x["arms"].values())==64 for x in ec["batches"])
    n=0
    shared={}
    for role in ROLES:
        stages=read(OUT/f"conditions-{role}.json")
        assert stages["dose_per_batch"]==32
        for r in stages["roots"]:
            payload=read(verify_asset(r["raw"]))
            assert len(payload["rows"])==r["slots"]==r["verified"]==64*len(payload["options"])
            combo={a["id"]:set() for a in payload["options"]}
            for row in payload["rows"]:
                assert row["verified"] and row["proof"]["status"]=="verified"
                combo[row["candidate"]].add((row["split"],row["draw"],row["sample"]))
            first=next(iter(combo.values()))
            assert len(first)==64 and len({q[2] for q in first})==64
            assert all(bucket==first for bucket in combo.values())
            parts=Counter(k[0] for k in first)
            assert parts=={"first":32,"second":32}
            key=payload["root"]
            assert shared.setdefault(key,first)==first
            n+=r["verified"]
    assert n==8128
    verify_asset(read(LOOP/"failure-witness.json")["cases"][0]["record"])
    assert read(OUT/"first-act-guards.json")["source"]==sha(EXT/"act1-route-results.json")
    return dict(fixed_roots=16,fixed_candidates=366,models=19,verified_complete_battles=95,
                verified_condition_labels=n,timing_paired=ec["seeds"],training=False)


def verify(record):
    for p in record["external"]+record["references"]:
        verify_asset(p)
    for p in record["local"]:
        assert local(REPO/p["path"])==p
    for p in record["jobs"]:
        x=read(REPO/p["path"])
        assert x["active_after"]==0 and not x["forced"] and not x.get("deadline_fired")
        assert not x["process_identity"] or win.process_identity(x["pid"])!=x["process_identity"]
        assert (RAW/x["log"]).is_file()
    assert assert_cells()==record["counts"]
    print(record["counts"],len(record["external"]),"external receipts,",len(record["jobs"]),"drained Windows Jobs")


def inventory():
    new=[receipt(f) for f in sorted(RAW.rglob("*")) if f.is_file()]
    pinned={r["path"]:r for r in new}
    refs={}
    paths=[f for f in sorted(OUT.rglob("*")) if f.is_file()]
    jobs=[local(f) for f in paths if f.parent.name=="jobs"]
    for f in paths:
        if f.suffix==".json" and f.parent.name!="jobs":
            for r in pins(read(f)):
                p=ASSET/r["path"]
                assert p.is_file(),r
                found=pinned.get(r["path"]) or refs.get(r["path"])
                if found is None:
                    found=refs[r["path"]]=receipt(p)
                assert found["sha256"]==r["sha256"]
    stable=[HISTORY/"archive.json",*sorted(HISTORY.glob("case-*/witness.json.gz")),
            EXT/"act1-route-policy.json",EXT/"act1-route-results.json",EXT/"archive.json",
            LOOP/"failure-witness.json",LOOP/"failure-diagnostic.json"]
    sources=[REPORT,*sorted(HERE.glob("*.py")),*stable,*paths]
    for md in (REPORT,OUT/"README.md"):
        for link in re.findall(r"\]\(([^\n)]+)\)",md.read_text(encoding="utf8")):
            target=(md.parent/link.split("#")[0]).resolve()
            assert target.exists() or target==OUT/"archive.json",(md,link)
    result=dict(base=BASE,counts=assert_cells(),local=[local(f) for f in sources],jobs=jobs,
                external=new,references=list(refs.values()),at=datetime.now().astimezone().isoformat())
    return result


if __name__=="__main__":
    args=ArgumentParser()
    args.add_argument("--verify",action="store_true")
    opt=args.parse_args()
    file=OUT/"archive.json"
    if opt.verify:
        verify(read(file))
    else:
        assert not file.exists()
        record=inventory()
        verify(record)
        save(file,record)
