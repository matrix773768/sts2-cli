"""Seal the raw ledgers, model/optimizer states, and inherited frozen assets."""
from datetime import datetime
import hashlib
import os
import sys
import time

from learn_paths import FAST,HARD,HERE,MODELS,OUT,PINS,RAW,REPO,RUN,bind,pinned,read,save
from guard import win


def local_sha(p):
    raw=p.read_bytes()
    if p.suffix in (".md",".py",".json"):
        raw=raw.replace(b"\r\n",b"\n")
    return hashlib.sha256(raw).hexdigest()


def verify():
    a=read(OUT/"archive.json")
    for p in a["local"]:
        assert local_sha(REPO/p["file"])==p["sha256"],p
    for item in read(OUT/"asset-index.json.gz"):
        pinned(item)
    for j in a["jobs"]:
        assert j["active_after"]==0 and win.process_identity(j["pid"])!=j["process_identity"],j
    print("Verified",a["assets"],"assets and",len(a["jobs"]),"drained Windows Jobs",flush=True)


def main():
    terminal=OUT/"archive.json"
    assert not terminal.exists()
    deadline=datetime.fromisoformat(os.environ["FAST1_DEADLINE"])
    assert deadline.tzinfo is not None and time.time()<deadline.timestamp()
    protocol=read(OUT/"protocol.json")
    assert datetime.fromisoformat(protocol["stop"])==deadline
    jobs=[]
    for path in sorted((OUT/"jobs").glob("*.json")):
        r=read(path)
        assert r["active_after"]==0 and r["deadline"]<=deadline.timestamp() and (RAW/r["log"]).is_file()
        assert r["process_identity"] is not None and win.process_identity(r["pid"])!=r["process_identity"]
        needed=("module","args","start","stop","exit","forced","active_after","deadline","pid","process_identity","log")
        jobs.append(dict({k:r[k] for k in needed},receipt=path.name))
    assert any(r["module"]=="report" and r["exit"]==0 for r in jobs)
    result=REPO/"docs/m1-rep-12j-hard-learn-results.md" if RUN=="first" else OUT/"results.md"
    local=[*sorted(HERE.glob("*.py")),*[f for f in sorted(OUT.rglob("*")) if f.is_file()],
           OUT.parent/"README.md",result,REPO/"docs/m1-rep-12j-research-contract.md"]
    external=[bind(f) for root in (RAW,MODELS) for f in sorted(root.rglob("*")) if f.is_file()]
    pinned_old=list(PINS.values())
    pinned_old.extend(read(HARD/f"battle-{v}.json")["definition"]["weight"] for v in ("V16384","V65536"))
    pinned_old.extend(dict(path=v["binary"],sha256=v["sha256"]) for v in read(FAST/"build-compact.json").values())
    pinned_old.append(read(REPO/"experiments/m1-rep-12b-night/tape-audit-gate.json")["binary"])
    inventory=read(HARD/"inventory.json")
    for room in ("Elite","Boss"):
        idx=inventory["rooms"][room]["index"]
        pinned_old.append(idx)
        pinned_old.extend(read(pinned(idx))["sources"])
    for stage in ("battle","natural"):
        for arm in ("A32","O64","O96","V16384","V65536"):
            pinned_old.extend(read(HARD/f"{stage}-{arm}.json")["files"])
    if (OUT/"rank-diagnostic.json").exists():
        pinned_old.extend(read(HARD/"diagnostic.json")["finished"])
    by_path={p["path"]:dict(path=p["path"],sha256=p["sha256"]) for p in [*pinned_old,*external]}
    asset_index=OUT/"asset-index.json.gz"
    save(asset_index,list(by_path.values()))
    local.append(asset_index)
    final=read(OUT/"summary.json")
    assert time.time()<deadline.timestamp()
    save(terminal,dict(base="4e7242d",assets=len(by_path),jobs=jobs,active_workers=0,
         outcome=dict(training=final["training"],development=final["development"],
                      confirmed=[x["name"] for x in final["confirmation"] if x["confirmed"]]),
         local=[dict(file=p.relative_to(REPO).as_posix(),sha256=local_sha(p)) for p in dict.fromkeys(local)],
         sealed=datetime.now(deadline.tzinfo).isoformat(),deadline=deadline.isoformat()))
    verify()


if __name__=="__main__":
    verify() if "--verify" in sys.argv else main()
