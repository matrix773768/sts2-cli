"""Bind the completed study's files, probes, jobs and external artefacts."""
from datetime import datetime
import hashlib

from study_paths import BASE, EVAL_STEPS, INDEX, OUT, RAW, REPO, STEPS, read, save, sha


def canonical(p):
    return hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def check_artifact(path, expected_sha, expected_bytes=None):
    if expected_bytes is not None:
        assert path.stat().st_size==expected_bytes, path
    assert sha(path)==expected_sha, path


def run():
    end=read(OUT/"training-end.json")
    freeze=read(OUT/"training-freeze.json")
    selected=read(OUT/"selection.json")
    points={}
    for p in sorted((OUT/"points").glob("*.json")):
        x=read(p)
        for key in ("training","deployment"):
            item=x[key]
            check_artifact(RAW/item["path"],item["sha256"],item["bytes"])
        points[str(x["step"])]=dict(receipt=sha(p),training=x["training"],deployment=x["deployment"])
    assert set(map(int,points))==set(STEPS) and end["step"]==STEPS[-1]
    assert selected["step"] in EVAL_STEPS
    assert freeze["cache"]==sha(OUT/"cache-index.json")
    for item in read(OUT/"cache-index.json")["files"]:
        check_artifact(RAW/item["file"],item["sha256"],item["bytes"])
    native=read(OUT/"new-dev-native-audit.json")
    assert native["identity"]==sha(OUT/"new-dev-index.json")
    assert native["room_groups"]==dict(Elite=512,Boss=512) and native["proof_hashes_rebuilt"]==3072
    assert read(OUT/"cache-contract.json")["raw_index"]==sha(INDEX)
    data=read(OUT/"dataset-audit.json")
    assert data["cache"]==freeze["cache"]
    exposure=data["world_exposure"]
    check_artifact(RAW/exposure["path"],exposure["sha256"])
    predictions={p.stem:read(p) for p in (OUT/"prediction").glob("*.json")}
    assert set(predictions)=={"old","JB",*(f"{step:05}" for step in STEPS)}
    for item in predictions.values():
        assert (item["new_groups"],item["legacy_groups"])==(1024,191)
        check_artifact(RAW/item["raw"],item["raw_sha256"])
    screen=read(OUT/"battle-screen.json")
    assert set(map(int,screen["points"]))==set(EVAL_STEPS) and screen["current_best"]==selected
    full=read(OUT/"battle-full.json")
    assert full["step"]==selected["step"]
    review=read(OUT/"mechanism-review.json")
    assert review["step"]==selected["step"] and len(review["cases"])==5
    assert all(item["verified"] for item in review["cases"])
    waves=[(v,dict(Hard=256,Natural=128)) for v in screen["points"].values()]
    waves.append((full["panels"],dict(Hard=1024,Natural=481)))
    waves.append(({"previously-opened":review["game"]},{"previously-opened":5}))
    for runs, sizes in waves:
        assert {k:v["complete"] for k,v in runs.items()}==sizes
        for r in runs.values():
            raw=r["records"]
            check_artifact(RAW/raw["path"],raw["sha256"])
            rows=read(RAW/raw["path"])
            assert len(rows)==r["complete"] and all(a["verified"] for a in rows)
    recovery=read(OUT/"recovery.json")
    assert recovery["formal_step"]==end["step"] and recovery["exact_first_and_second_sample"]
    jobs={}
    successes=set()
    for p in sorted((OUT/"jobs").glob("*.json")):
        j=read(p)
        assert j["active_after"]==0
        if j["exit"]==0 and not j["forced"]:
            successes.add(j["module"])
        jobs[p.name]=dict(sha256=sha(p),exit=j["exit"],forced=j["forced"],active_after=j["active_after"],
                          wall_s=j["stop"]-j["start"],cpu_s=j["cpu"],peak_mb=j["peak_mb"])
    assert {"dev_produce","encode_corpus","train_value","predict_value","battle_eval","recovery_check",
            "mechanism_review","audit_results"}<=successes
    paths={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob("*") if p.is_file() and p.name!="archive.json"}
    result=dict(base=BASE,finished_at=datetime.now().astimezone().isoformat(),deadline=read(OUT/"budget.json"),
                formal_step=end["step"],qualified=selected["qualified"],selected=selected["step"],
                deployment=points[str(selected["step"])]["deployment"],checkpoints=points, jobs=jobs,
                active_research_workers=0,source_cache=sha(OUT/"cache-index.json"),outputs=paths,
                frozen_data=sha(INDEX),engine_sources={p.name:canonical(p) for p in
                sorted((REPO/"engine/TemporalLearn").glob("*.py"))},
                contract=sha(REPO/"docs/m1-rep-12-temp-2b-research-contract.md"),
                report=canonical(REPO/"docs/m1-rep-12-temp-2b-results.md"))
    save(OUT/"archive.json",result)
    print("Bound",len(paths),"study files and",len(points),"recoverable checkpoints")

if __name__=="__main__":run()
