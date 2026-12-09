"""Reverify OUTER-4 lineage, external evidence, and drained Windows Jobs."""
from datetime import datetime
from time import perf_counter,time

from op_paths import DOMAINS, HERE, OUT, OV, POLICY, RAW, REPO, WEIGHTS, deadline, open_pin, pin, play_plan, read, save, sha
from guard import win


def archive():
    began=perf_counter()
    assert time()<deadline("hard") and not (OUT/"archive.json").exists()
    source=read(OUT/"source-lock.json")
    assert source["policy"]==sha(POLICY)
    verified={}

    def verify(ref):
        path=ref["path"]
        if path in verified:
            assert ref["sha256"]==verified[path]["sha256"]
        else:
            open_pin(ref)
            verified[path]=ref

    for ref in source["models"].values():
        verify(ref)
    native=OUT/"native.json"
    if native.exists():
        for name,ref in read(native).items():
            if name!="recipe":
                verify(ref)
    historical_seeds=set()
    cache={}
    for role in ("train","dev","confirm"):
        upstream=OV/f"production-{role}.json"
        assert sha(upstream)==source["history"][role]["manifest"]
        old=OV/f"labels-{role}.json"
        assert sha(old)==source["history"][role]["legacy_labels"]
        upstream_pins={r["spec"]["seed"]:r["file"] for r in read(upstream)["pins"]}
        seeds=set(upstream_pins)
        assert not historical_seeds&seeds
        historical_seeds.update(seeds)
        manifest=OUT/f"labels-{role}.json"
        if manifest.exists():
            index=read(manifest)
            assert index["source"]==sha(upstream) and index["legacy"]==sha(old)
            seen=set()
            for r in index["index"]:
                assert not seen&set(r["worlds"])
                seen.update(r["worlds"])
                for seed,h in zip(r["worlds"],r["source_fingerprints"],strict=True):
                    assert upstream_pins[seed]["sha256"]==h
                    verify(upstream_pins[seed])
                for k in ("tensors","legacy","records"):
                    verify(r[k])
            if index["complete"]:
                assert seen==seeds
            cache[role]=len(seen)
            print("verified historical",role,len(seen),flush=True)
    probe=OUT/"label-probe-train.json"
    if probe.exists():
        for r in read(probe)["index"]:
            verify(r["tensors"])
    prior=set()
    panels={}
    for role in ("engineering","pilot","pilot-card","screen","confirm"):
        path=play_plan(role)
        if not path.exists():
            continue
        plan=read(path)
        lo,n=DOMAINS["pilot" if role=="pilot-card" else role]
        seeds=set(plan["seeds"])
        assert len(seeds)==len(plan["seeds"]) and all(lo<=s<lo+n for s in seeds) and not historical_seeds&seeds
        if role=="pilot-card":
            assert seeds==set(read(OUT/"plan-pilot.json")["seeds"]) and plan["reused_pilot"]==sha(OUT/"plan-pilot.json")
        else:
            assert not prior&seeds
            prior.update(seeds)
        if role in ("screen","confirm"):
            assert plan["model_seal"]==sha(OUT/"model-sealed.json") and plan["scope_lock"]==sha(OUT/"scope-lock.json")
        if role=="confirm":
            selection=read(OUT/"screen-selection.json")
            assert plan["screen_lock"]==sha(OUT/"screen-selection.json") and plan["variants"]==selection["variants"]
            if path.name=="plan-confirm-amended.json":
                old=OUT/"plan-confirm.json"
                amendment=OUT/"confirm-amendment.json"
                original=read(old)
                change=read(amendment)
                assert plan["supersedes"]==change["old_plan"]==sha(old) and plan["amendment"]==sha(amendment)
                assert len(original["seeds"])==selection["confirmation_count"]==change["old_count"]
                assert plan["seeds"]==original["seeds"][:change["new_count"]] and len(seeds)==change["new_count"]
                stop_receipt=OUT/"jobs"/change["original_dispatcher"]
                assert sha(stop_receipt)==change["original_drain"] and read(stop_receipt)["active_after"]==0
                for r in change["retained_batches"]:
                    part=read(RAW/"play/confirm"/r["name"])
                    assert part["rows"]==r["rows"] and part["seeds"]==r["seeds"] and part["raw"]["sha256"]==r["raw_sha"]
            else:
                assert len(seeds)==selection["confirmation_count"]
        manifest=OUT/f"play-{role}.json"
        if not manifest.exists():
            continue
        receipts=read(manifest)
        assert sha(path)==receipts["plan"] and len(seeds)==receipts["assigned"]
        seen=set()
        for r in receipts["parts"]:
            assert set(r["seeds"])<=seeds and not seen&set(r["seeds"])
            seen.update(r["seeds"])
            verify(r["raw"])
        result=OUT/f"analysis-{role}.json"
        if result.exists() and role!="pilot-card":
            data=read(result)
            assert data["plan"]==receipts["plan"]
            verify(data["worlds"]); verify(data["cases"])
        panels[role]=dict(assigned=len(seeds),processed=receipts["processed"])
        print("verified native panel",role,receipts["processed"],flush=True)
        if role=="confirm" and path.name=="plan-confirm-amended.json":
            for raw in (RAW/"play/confirm").glob("*.json.gz"):
                verify(pin(raw))
    seal=OUT/"model-sealed.json"
    if seal.exists():
        record=read(seal)
        config=read(OUT/"training-freeze.json")
        assert record["freeze"]==sha(OUT/"training-freeze.json")
        assert all(sha(HERE/name)==h for name,h in config["code"].items())
        verify(config["initial"]); verify(record["latest_file"])
        for r in record["best"].values():
            verify(r["file"])
    for path in WEIGHTS.glob("*.pt"):
        verify(pin(path))
    pred=OUT/"historical-analysis.json"
    if pred.exists():
        data=read(pred)
        assert data["seal"]==sha(seal)
        for p in data["data"].values():
            verify(p["predictions"])
    if (OUT/"boss-entries.json").exists():
        score=read(OUT/"boss-entries.json")
        assert score["source"]==sha(OUT/"analysis-confirm.json")
        verify(score["evidence"])
    if (OUT/"boss-assay-lock.json").exists():
        lock=read(OUT/"boss-assay-lock.json")
        assert lock["confirmation"]==sha(OUT/"analysis-confirm.json") and lock["rule"]==sha(OUT/"boss-assay-rule.json")
        verify(lock["selected"])
    if (OUT/"boss-assay-results.json").exists():
        assay=read(OUT/"boss-assay-results.json")
        assert assay["lock"]==sha(OUT/"boss-assay-lock.json")
        verify(assay["proof"])
    jobs=[]
    receipts=sorted((OUT/"jobs").glob("*.json"))
    assert {p.stem for p in receipts}=={p.stem for p in RAW.glob("op_*.log")},"A research Job is still active or missing its drain receipt"
    for path in receipts:
        r=read(path)
        assert r["active_after"]==0 and win.process_identity(r["pid"])!=r["process_identity"]
        assert r["deadline"]==deadline("hard")
        verify(pin(RAW/r["log"]))
        jobs.append({k:r[k] for k in ("module","args","start","stop","active_after","exit","peak_mb","cpu","forced","log")})
    assert time()<deadline("hard")
    index=OUT/"external-index.json.gz"
    save(index,sorted(verified.values(),key=lambda x:x["path"]))
    save(OUT/"archive.json",dict(at=datetime.now().astimezone().isoformat(),assets=len(verified),
         bytes=sum(r.get("bytes",0) for r in verified.values()), policy=sha(POLICY),external_index=sha(index),
         historical_worlds=cache,panels=panels,jobs=jobs,active_jobs=0,wall_s=perf_counter()-began,
         code={file.relative_to(REPO).as_posix():sha(file) for file in HERE.glob("*.py")}))
    print("verified",len(verified),"external assets and",len(jobs),"drained Windows Jobs",flush=True)


if __name__=="__main__":
    archive()
