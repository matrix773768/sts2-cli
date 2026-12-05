"""Seal TEMP-1 evidence separately from frozen production assets."""
import argparse
from datetime import datetime
import hashlib
import os
from time import time

from temporal_features import FPS, SCHEMA
from temp_paths import BASE, FAST, HARD, HERE, LEARN, OUT, PINS, RAW, REPO, REVIEW, bind, pinned, read, save, sha
from guard import win

REPORT = REPO / "docs/m1-rep-12-temp-1-results.md"


def local(pin):
    data = pin.read_bytes()
    if pin.suffix in (".md", ".py", ".json"):
        data = data.replace(b"\r\n", b"\n")
    return dict(file=pin.relative_to(REPO).as_posix(), sha256=hashlib.sha256(data).hexdigest())


def job_evidence():
    jobs = []
    pins = []
    for file in sorted((OUT/"jobs").glob("*.json")):
        job = read(file)
        assert not job["active_after"] and job["process_identity"] is not None
        assert win.process_identity(job["pid"]) != job["process_identity"]
        jobs.append(dict(receipt=file.name, module=job["module"], args=job["args"], exit=job["exit"],
                         wall_s=job["stop"]-job["start"], cpu_s=job["cpu"], peak_mib=job["peak_mb"],
                         active_after=job["active_after"], forced=job["forced"], stopped=job["stop"]))
        pins.append(bind(RAW/job["log"]))
    for required in ("temporal_coverage", "validate", "performance"):
        assert any(j["module"]==required and j["exit"]==0 and j["args"]==[] for j in jobs)
    return jobs, pins


def measurements():
    v = read(OUT/"validation.json")
    c = read(OUT/"coverage.json")
    raw = OUT/"performance-ledger.json.gz"
    p = read(raw if raw.exists() else OUT/"performance.json")
    assert v["schema"]==c["schema"]==p["schema"]==SCHEMA
    assert c["strata"]["all"]["windows"][0]["C"]==90811 and c["shard_count"]==2048
    assert c["teacher"]["budget"]=="O96" and c["teacher"]["teacher"]=="old C"
    assert v["privacy"]["counts"]["order_swaps"]==v["privacy"]["counts"]["rng_replacements"]==5
    assert v["checks"]["checks"]["historical_candidates"]==366
    assert not p["provisional"] and len(p["arms"])==24 and len(p["panel"])==48
    assert all(r["independent_proof"]==r["fights"]==48 for r in p["arms"])
    assert p["parity"]["old/strict_identical"]==p["parity"]["T0-init/strict_identical"]==192
    assert p["parity"]["T1-init/strict_identical"]==p["parity"]["bypass-T1/strict_identical"]==192
    return v,c,p


def stash_preview():
    for name in ("coverage-preview.json", "performance-preview.json", "validation-preview.json", "performance.json"):
        path = OUT/name
        if path.exists():
            dst = RAW/("original-" + name)
            assert not dst.exists()
            path.replace(dst)


def seal():
    ending = datetime.fromisoformat(os.environ["FAST1_DEADLINE"])
    assert ending.tzinfo is not None and time()<ending.timestamp()
    archive = OUT/"archive.json"
    assert not archive.exists()
    v,c,p = measurements()
    raw = OUT/"performance-ledger.json.gz"
    save(raw,p)
    save(OUT/"performance-summary.json", {**p, "arms":[{k:v for k,v in a.items() if k!="rows"} for a in p["arms"]]})
    stash_preview()
    jobs, assets = job_evidence()
    assets.extend(v["checks"]["init_weights"])
    assets.append(p["micro"]["raw_menus"])
    assets.extend([PINS["value"], PINS["greedy"], PINS["combat"]])
    build = read(FAST/"build-compact.json")["O64"]
    assets.append(dict(path=build["binary"], sha256=build["sha256"]))
    for pin in assets:
        pinned(pin)
    files = [REPORT, *sorted(HERE.glob("*.py")), *sorted(x for x in OUT.rglob("*") if x.is_file()),
             LEARN/"train-O96.json", LEARN/"confirmation-seal.json", REVIEW/"archive.json",
             HARD/"panel.json", FAST/"build-compact.json"]
    save(archive,dict(base=BASE,schema=SCHEMA,rules=FPS,end=ending.isoformat(),sealed=datetime.now(ending.tzinfo).isoformat(),
                      source={"C":90811,"shards":2048,"verified_fights":16384}, replays=sum(r["fights"] for r in p["arms"]),
                      jobs=jobs, active_workers=0, assets=assets, workspace=[local(x) for x in files]))


def verify():
    a=read(OUT/"archive.json")
    assert a["active_workers"]==0 and a["schema"]==SCHEMA
    for pin in a["workspace"]:
        assert local(REPO/pin["file"])==pin
    for p in a["assets"]:
        pinned(p)
    jobs,_=job_evidence()
    assert jobs==a["jobs"]
    measurements()
    print("Archive verified", len(a["workspace"]), "workspace files,", len(a["assets"]), "external pins,", len(jobs), "drained Windows Jobs")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--verify",action="store_true")
    if not parser.parse_args().verify:
        seal()
    verify()
