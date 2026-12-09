"""Verify OUTER-3 evidence and account for every supervised research job."""
from argparse import ArgumentParser
from datetime import datetime
from time import perf_counter,time

from bs_paths import ASSET, BUILD, HERE, OUT, POLICY, RAW, REPO, WEIGHTS, deadline, open_pin, pin, read, save, sha
from guard import win


def archive(preflight=False):
    assert not (OUT / "archive.json").exists()
    began=perf_counter()
    assert time()<deadline("hard")
    lineage=read(OUT/"lineage.json")
    production=read(OUT/"production-progress.json")
    assert lineage["policy"]==sha(POLICY) and production["freeze"]==sha(OUT/"production-freeze.json")
    assert preflight or production["stop"]!="running"
    streams=[production]
    supplement=OUT/"supplement-progress.json"
    if supplement.exists():
        extra=read(supplement)
        assert extra["freeze"]==sha(OUT/"supplement-freeze.json")
        assert preflight or extra["stop"]!="running"
        streams.append(extra)
    verified={}
    train_worlds=set()
    independent=set()
    def verify(ref):
        if ref["path"] in verified:
            assert ref["sha256"]==verified[ref["path"]]["sha256"]
        else:
            open_pin(ref)
            verified[ref["path"]]=ref

    for path in (OUT/"native-collector.json",OUT/"native-proof.json"):
        for k,ref in read(path).items():
            if k in ("binary","source","entry","progress","cargo","prior"):
                verify(ref)
    verify(lineage["reference"])
    verify(lineage["ov_model"])
    legacy=read(OUT/"reuse-bv1.json")
    verify(legacy["labels"])
    train_worlds.update(r["seed"] for r in read(open_pin(legacy["labels"])))
    ov=read(OUT/"reuse-ov2.json")
    for row in ov["shards"]:
        verify(row["file"])
        train_worlds.update(row["worlds"])
    for phase in ("pilot","dev","confirm","marginal","relic"):
        plan=OUT/f"battle-plan-{phase}.json.gz"
        stage=OUT/f"battle-{phase}.json"
        if not plan.exists() or not stage.exists():
            continue
        batch=read(stage)
        assert sha(plan)==batch["plan"]
        cases=read(plan)
        ids={r["id"] for r in cases}
        assert len(ids)==len(cases)==batch["planned"]
        if phase!="pilot":
            independent.update(r["seed"] for r in cases)
        for part in batch["shards"]:
            assert set(part["planned"])<=ids
            verify(part["labels"])
            verify(part["native"])
    print("verified baseline, compact reuse and independent panels",len(verified),flush=True)
    stream_labels=0
    for ledger in streams:
        for b in ledger["batches"]:
            plan=RAW/b["plan_path"]
            assert sha(plan)==b["plan"]
            verify(pin(plan))
            cases=read(plan)
            ids={r["id"] for r in cases}
            assert len(ids)==len(cases)==b["planned"]
            train_worlds.update(r["seed"] for r in cases)
            for part in b["shards"]:
                assert set(part["planned"])<=ids
                verify(part["labels"])
                verify(part["native"])
                stream_labels+=part["counts"].get("verified",0)
            if b["batch"]%60==0:
                print("verified production through batch",b["role"],b["batch"],flush=True)
    assert stream_labels==sum(s["counts"].get("verified",0) for s in streams)
    assert not train_worlds & independent
    for row in read(OUT/"fresh-sources.json")["pins"]:
        assert row["spec"]["seed"] not in train_worlds
        verify(row["file"])
    extension=OUT/"training-world-progress.json"
    if extension.exists():
        ledger=read(extension)
        freeze_path=OUT/"training-world-freeze.json"
        frozen=read(freeze_path)
        assert ledger["freeze"]==sha(freeze_path)
        assert preflight or ledger["stop"]!="running"
        verify(frozen["collector"])
        verify(frozen["proof"])
        base,n=frozen["domain"]
        from collections import Counter
        counts=Counter()
        requested=set()
        for batch in ledger["batches"]:
            verify(batch["file"])
            block=read(open_pin(batch["file"]))
            seeds={s["seed"] for s in block["specs"]}
            assert len(seeds)==batch["planned"] and not seeds & (requested|train_worlds|independent)
            assert all(base<=s<base+n for s in seeds)
            requested.update(seeds)
            assert len(block["results"])==batch["attempted"]
            for row in block["results"]:
                seed=row["spec"]["seed"]
                assert seed in seeds
                if "evidence" in row:
                    verify(row["evidence"])
                if "labels" in row:
                    assert len(row["labels"])==row["counts"].get("natural",0)+row["counts"].get("assay",0)
                    assert all(lbl["seed"]==seed for lbl in row["labels"])
                    train_worlds.add(seed)
            counts.update(batch["counts"])
        assert counts==ledger["counts"] and len(requested)==ledger["planned"]
    if (OUT/"model-sealed.json").exists():
        seal=read(OUT/"model-sealed.json")
        assert seal["freeze"]==sha(OUT/"training-freeze.json")
        verify(seal["latest_file"])
        for a in seal["best"].values():
            verify(a["file"])
    for path in sorted(WEIGHTS.glob("*.pt")):
        entry=pin(path)
        verify(entry)
    if (OUT/"confirmation-analysis.json").exists():
        verify(read(OUT/"confirmation-analysis.json")["raw"])
    jobs=[]
    completed=sorted((OUT/"jobs").glob("*.json"))
    if not preflight:
        assert {p.stem for p in completed}=={log.stem for log in RAW.glob("bs_*.log")}, "A Job has an open or missing receipt"
    for receipt in completed:
        r=read(receipt)
        assert r["active_after"]==0 and win.process_identity(r["pid"])!=r["process_identity"]
        assert r["deadline"]==deadline("hard")
        log=pin(RAW/r["log"])
        verify(log)
        samples=r["samples"]
        gpus=[g for s in samples for g in (s.get("gpus") or [])]
        job={k:r[k] for k in ("module","args","start","stop","exit","forced","deadline_fired","cpu","peak_mb","active_after")}
        jobs.append(job|dict(log=log["path"], seconds=r["stop"]-r["start"],
           ram_available_min=min((s["ram_mb"] for s in samples if s.get("ram_mb") is not None),default=None),
           peak_gpu=max((s["used_mb"] for s in gpus if s.get("used_mb") is not None),default=None)))
    if preflight:
        print("preflight verified",len(verified),"assets and",len(jobs),"completed Jobs",flush=True)
        return
    assert time()<deadline("hard")
    index=OUT/"external-index.json.gz"
    save(index,sorted(verified.values(),key=lambda x:x["path"]))
    save(OUT/"archive.json",dict(at=datetime.now().astimezone().isoformat(),hard=read(OUT/"clock.json")["hard"],
         policy=sha(POLICY),base=lineage["base"],external_sha256=sha(index),assets=len(verified),
         bytes=sum(x.get("bytes",0) for x in verified.values()),jobs=jobs,train_worlds=len(train_worlds),
         independent_worlds=len(independent),active_jobs=0,production=sha(OUT/"production-progress.json"),
         supplement=sha(supplement) if supplement.exists() else None,
         modules={p.relative_to(REPO).as_posix():sha(p) for p in (*HERE.glob("*.py"),*HERE.glob("*.rs"))},
         wall_s=perf_counter()-began))
    print("archived",len(verified),"verified external assets and",len(jobs),"drained Jobs",flush=True)


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--preflight",action="store_true",help="Verify current immutable receipts without publishing an archive")
    archive(preflight=parser.parse_args().preflight)
