"""Seal evidence and verify the absolute deadline and Windows Job drain receipts."""
from datetime import datetime
import hashlib
import os
import sys
import time

from hard_paths import FAST, HERE, OUT, RAW, REPO, bind, pinned, read, save
from guard import win


def local_digest(path):
    data=path.read_bytes()
    if path.suffix in (".md",".py",".json"):
        data=data.replace(b"\r\n",b"\n")
    return hashlib.sha256(data).hexdigest()


def verify():
    manifest=read(OUT/"archive.json")
    for p in manifest["local"]:
        assert local_digest(REPO/p["path"])==p["sha256"],p
    for p in read(OUT/"asset-index.json.gz"):
        pinned(p)
    for j in manifest["jobs"]:
        assert j["active_after"]==0 and win.process_identity(j["pid"])!=j["identity"],j
        assert j["deadline"]<=manifest["deadline_epoch"],j
    print("Verified",manifest["external_files"],"assets and",len(manifest["jobs"]),"drained Jobs",flush=True)


def main():
    terminal=OUT/"archive.json"
    assert not terminal.exists(),terminal
    deadline=datetime.fromisoformat(os.environ["FAST1_DEADLINE"])
    assert deadline.tzinfo is not None
    assert time.time()<deadline.timestamp()
    jobs=[]
    for p in sorted((OUT/"jobs").glob("*.json")):
        receipt=read(p)
        assert receipt["active_after"]==0
        assert receipt["deadline"]<=deadline.timestamp()
        assert (RAW/receipt["log"]).is_file()
        assert receipt["process_identity"] and win.process_identity(receipt["pid"])!=receipt["process_identity"]
        keys=("module","args","start","stop","exit","forced","active_after","deadline","pid","log")
        jobs.append(dict({k:receipt[k] for k in keys},identity=receipt["process_identity"],
                         receipt=p.relative_to(OUT).as_posix()))
    assert jobs and any(j["module"]=="report" and j["exit"]==0 for j in jobs)
    assert (OUT/"panel.json").is_file() and (OUT/"metrics.json").is_file()
    run_pins=[bind(p) for p in sorted(RAW.rglob("*")) if p.is_file()]
    hist=REPO/"experiments/m1-rep-12h-night"
    pins=list(read(hist/"protocol.json")["assets"].values())
    pins.append(read(hist/"build.json")["executable"])
    pins.append(read(REPO/"experiments/m1-rep-12g/build.json")["executable"])
    pins.append(read(REPO/"experiments/m1-rep-12f/build.json")["executable"])
    pins.append(read(REPO/"experiments/m1-rep-12b-night/tape-audit-gate.json")["binary"])
    for arm in ("h1","h2"):
        pins.extend(p["weight"] for p in read(hist/f"battle-{arm}.json")["identities"].values() if "weight" in p)
    for p in read(REPO/"experiments/m1-rep-12f/evaluation-seal.json")["weights"].values():
        pins.append(p)
    fit=read(REPO/"experiments/m1-rep-12g/fit-main.json")["selected"]
    pins.extend(fit[k]["weight"] for k in ("B1","C1"))
    for p in read(REPO/"experiments/m1-infra-fast-1/first/build-compact.json").values():
        pins.append(dict(path=p["binary"],sha256=p["sha256"]))
    if (OUT/"eel.json").is_file():
        pins.append(read(OUT/"eel.json")["source"])
    wrigglers=read(hist/"h0-wrigglers.json")
    pins.extend(wrigglers[k] for k in ("source","raw"))
    scenes=read(FAST/"physical-review-index.json")["scenes"]
    pins.extend(dict(path="experiment-logs/infra-fast-1/first/public-review/"+s["file"],sha256=s["sha256"])
                for s in scenes)
    for pin in pins:
        pinned(pin)
    inputs=[dict(path=p["path"],sha256=p["sha256"]) for p in pins]
    if (OUT/"inventory.json").exists():
        for x in read(OUT/"inventory.json")["rooms"].values():
            inventory=read(pinned(x["index"]))
            inputs.extend(dict(path=p["path"],sha256=p["sha256"]) for p in inventory["sources"])
    external={p["path"]:p for p in [*run_pins,*inputs]}
    index=OUT/"asset-index.json.gz"
    save(index,list(external.values()))
    report=REPO/"docs/m1-rep-12i-hard-results.md" if OUT.name=="m1-rep-12i-hard" else OUT/"results.md"
    local=[*sorted(HERE.glob("*.py")),*[p for p in sorted(OUT.rglob("*")) if p.is_file()],
           report,REPO/"docs/m1-rep-12i-research-contract.md",REPO/"docs/research-direction-and-value-model.md"]
    local_pins=[dict(path=p.relative_to(REPO).as_posix(),sha256=local_digest(p)) for p in dict.fromkeys(local)]
    assert time.time()<deadline.timestamp()
    save(terminal,dict(base="c812daf",deadline=deadline.isoformat(),deadline_epoch=deadline.timestamp(),
                        sealed=datetime.now(deadline.tzinfo).isoformat(),local=local_pins,jobs=jobs,
                        external_files=len(external),index=index.name,active_workers=sum(j["active_after"] for j in jobs),
                        trained_steps=0))
    verify()


if __name__=="__main__":
    verify() if "--verify" in sys.argv else main()
