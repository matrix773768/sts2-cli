"""Seal OUTER-1 work, paths and fixed labels without touching predecessor assets."""
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from time import perf_counter,time

from bv_paths import ASSET, BASE, CHECKPOINT, CLOCK, HERE, OUT, POLICY, PRIOR, RAW, REPO, deadline, pin, read, save, sha
from chance_archive import references,verify
from guard import win


def archive():
    begin=perf_counter()
    assert time()<deadline("absolute")
    analysis=read(OUT/"confirmation-analysis.json")
    sealed=read(OUT/"model-sealed.json")
    assert analysis["sealed"]==sha(OUT/"model-sealed.json")
    assert 8192<=sealed["updates"]<=32768
    assert all(read(OUT/f"labels-{r}-main.json.gz")["summary"]["assigned"]==
               read(OUT/f"labels-{r}-main.json.gz")["summary"]["received"]
               for r in ("train","dev","confirm","marginal"))
    jobs=[]
    external=[]
    for p in sorted((OUT/"jobs").glob("*.json")):
        row=read(p)
        assert row["active_after"]==0 and win.process_identity(row["pid"])!=row["process_identity"]
        assert row["deadline"]==deadline("hard")
        log=pin(RAW/row["log"])
        external.append(log)
        names=("module","args","start","stop","exit","forced","deadline_fired","cpu","peak_mb","active_after")
        samples=row["samples"]
        gpus=[g for s in samples for g in s.get("gpus",[])]
        jobs.append(dict(**{k:row[k] for k in names},log=log,id=p.stem,
           min_available_ram_mb=min((s["ram_mb"] for s in samples),default=None),
           sys_peak_vram_mb=max((g["used_mb"] for g in gpus),default=None)))
    work=[p for p in OUT.rglob("*") if p.is_file() and p.name not in ("archive.json","external-index.json.gz")]
    for obj in (read(POLICY),read(PRIOR/"native-collector.json"),read(PRIOR/"native-proof.json")):
        external.extend(references(obj))
    for p in work:
        if p.name.endswith((".json",".json.gz")):
            external.extend(references(read(p)))
    pinned=verify(external)
    build=ASSET/"engine-builds/rep20-outer-1/enemy"
    for root in (RAW,CHECKPOINT,build):
        for p in root.rglob("*"):
            if not p.is_file() or p.name.endswith((".writing",".partial")) or (root==build and "target" in p.parts):
                continue
            v=pin(p)
            assert v["path"] not in pinned or pinned[v["path"]]["sha256"]==v["sha256"]
            pinned[v["path"]]=v
    index=OUT/"external-index.json.gz"
    save(index,sorted(pinned.values(),key=lambda d:d["path"]))
    work += [index,POLICY,REPO/"docs/CODEX_HANDOFF.md"]
    work += [REPO/"docs"/f"m1-rep-20-outer-1-{n}.md" for n in ("contract","architecture","results")]
    work.append(REPO/"docs/m1-rep-20-outer-design-notes.md")
    work += list(HERE.glob("*.py"))
    retain=[p.name for p in sorted(RAW.glob("tmp*")) if p.is_dir()]
    save(OUT/"archive.json",dict(base=BASE,archived=datetime.now().astimezone().isoformat(),clock=CLOCK,
         policy=sha(POLICY),official_battle="B2-NBC",training_updates=sealed["updates"],selection=sealed["best"],
         previous=sha(PRIOR/"archive.json"),active_workers=0,retained_scratch=retain,
         external_count=len(pinned),external_bytes=sum(o.get("bytes",o.get("size",0)) for o in pinned.values()),
         external_index=sha(index),wall_s=perf_counter()-begin,jobs=jobs,
         workspace={p.relative_to(REPO).as_posix():sha(p) for p in work},
         normalized={p.relative_to(REPO).as_posix():sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                     for p in work if p.suffix!=".gz"}))
    print("sealed",len(jobs),"drained jobs,",len(pinned),"verified external files",flush=True)


if __name__=="__main__":
    archive()
