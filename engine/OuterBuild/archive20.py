"""Verify evidence pins and drained Windows Jobs before sealing this run."""
from datetime import datetime
from hashlib import sha256
from time import perf_counter, time

from paths20 import BUILD, CLOCK, HERE, OUT, POLICY, RAW, REPO, deadline, pin, read, save, sha, sources
from chance_archive import references, verify
from guard import win

NAME="m1-rep-20-outer-0"


def run():
    start=perf_counter()
    assert time()<deadline("absolute")
    isolation=sources()
    resolved={}
    for role,(base,count) in isolation["domains"].items():
        path=OUT/f"sources-{role}.json.gz"
        if path.is_file():
            rows=read(path)["rows"]
            ids=[r["seed"] for r in rows]
            assert len(ids)==len(set(ids)) and all(base<=s<base+count for s in ids)
            resolved[role]=dict(n=len(ids),source=sha(path))
    save(OUT/"source-isolation.json",dict(**isolation,observed=resolved))
    files=[]
    jobs=[]
    for path in sorted((OUT/"jobs").glob("*.json")):
        receipt=read(path)
        assert receipt["active_after"]==0 and win.process_identity(receipt["pid"])!=receipt["process_identity"]
        assert receipt["deadline"]==deadline("hard")
        log=pin(RAW/receipt["log"])
        files.append(log)
        useful=("module","args","start","stop","pid","exit","forced","deadline_fired","active_after","cpu","peak_mb")
        samples=receipt["samples"]
        gpus=[gpu for s in samples for gpu in s.get("gpus",())]
        jobs.append(dict(**{k:receipt[k] for k in useful},receipt=path.relative_to(REPO).as_posix(),log=log,
                  min_ram_mb=min((s["ram_mb"] for s in samples),default=None),
                  min_disk_mb=min((s["disk_mb"] for s in samples),default=None),
                  max_vram_mb=max((g["used_mb"] for g in gpus),default=None)))
    retained_scratch=[p.relative_to(RAW).as_posix() for p in sorted(RAW.glob("tmp*")) if p.is_dir()]
    # Failed runs can leave evidence in scratch. The owning Jobs have drained
    # and the external index below preserves the remaining files in place.
    logs={j["log"]["path"] for j in jobs}
    unreceipted=[pin(p) for p in RAW.glob("*.log") if p.relative_to(RAW.parents[2]).as_posix() not in logs]
    for obj in (read(POLICY),read(OUT/"native-collector.json"),read(OUT/"native-proof.json")):
        files.extend(references(obj))
    workspace=[p for p in OUT.rglob("*") if p.is_file() and p.name not in ("archive.json","external-index.json.gz")]
    for path in workspace:
        if path.name.endswith((".json",".json.gz")):
            files.extend(references(read(path)))
    pinned=verify(files)
    for root in (RAW,BUILD):
        for path in sorted(root.rglob("*")):
            if path.is_file() and not path.name.endswith((".writing",".partial")):
                if root==BUILD and any(part.endswith("-target") for part in path.parts):
                    continue
                asset=pin(path)
                assert asset["path"] not in pinned or pinned[asset["path"]]["sha256"]==asset["sha256"]
                pinned[asset["path"]]=asset
    index=OUT/"external-index.json.gz"
    save(index,sorted(pinned.values(),key=lambda p:p["path"]))
    workspace += [index,POLICY,REPO/"docs/CODEX_HANDOFF.md",
                  REPO/"docs"/(NAME+"-contract.md"),REPO/"docs"/(NAME+"-results.md")]
    workspace += [p for p in HERE.iterdir() if p.suffix in (".py",".rs")]
    info=dict(clock=CLOCK,archived=datetime.now().astimezone().isoformat(),active=0,training_updates=0,
        baseline=read(POLICY)["id"],jobs=jobs,unreceipted=unreceipted,retained_scratch=retained_scratch,external_files=len(pinned),
        external_bytes=sum(p.get("bytes",p.get("size",0)) for p in pinned.values()),external_index=sha(index),
        cpu_s=sum(j["cpu"] for j in jobs),max_job_mb=max(j["peak_mb"] for j in jobs),
        wall_s=perf_counter()-start,workspace={p.relative_to(REPO).as_posix():sha(p) for p in workspace},
        normalized_lf={p.relative_to(REPO).as_posix():sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                       for p in workspace if p.suffix!=".gz"})
    save(OUT/"archive.json",info)
    print("archive",info["external_files"],"assets",len(jobs),"drained Jobs",round(info["wall_s"],2),"s")


if __name__=="__main__":
    run()
