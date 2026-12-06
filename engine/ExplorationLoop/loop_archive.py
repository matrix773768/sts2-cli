"""Seal the reproduction index after all research Jobs have drained."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from statistics import fmean
from time import time

from loop_paths import CLOCK, FAST, HERE, OUT, RAW, REPO, cutoff, open_pin, pin, read, save, sha
from runtime_audit import identity
from shared_paths import OUT as SEARCH1


def refs_in(items):
    found={}
    def visit(x):
        if isinstance(x,dict):
            if isinstance(x.get("path"),str) and isinstance(x.get("sha256"),str):
                path=x["path"]
                assert path not in found or found[path]["sha256"]==x["sha256"]
                found[path]=x
            else:
                for v in x.values():visit(v)
        elif isinstance(x,list):
            for v in x:visit(v)
    for item in items:visit(item)
    return found


def job_stats(job):
    samples=job["samples"]
    gpus=[g for s in samples for g in (s.get("gpus") or [])]
    times=[s["system_cpu"] for s in samples if s.get("system_cpu")]
    if len(times)>1 and times[-1][1]>times[0][1]:
        idle=times[-1][0]-times[0][0]
        duration=times[-1][1]-times[0][1]
        cpu_pct=100*(1-idle/duration)
    else:cpu_pct=None
    ram=[q["ram_mb"] for q in samples if q.get("ram_mb") is not None]
    util=[g["utilization_pct"] for g in gpus if g.get("utilization_pct") is not None]
    vram=[g["used_mb"] for g in gpus if g.get("used_mb") is not None]
    return dict(stage=job["module"],args=job["args"],status=job["exit"],active=job["active_after"],
                elapsed=job["stop"]-job["start"],cpu_s=job["cpu"],whole_host_cpu_pct=cpu_pct,
                peak_job_mb=job["peak_mb"],minimum_available_ram_mb=min(ram,default=None),
                gpu_mean_pct=fmean(util) if util else None,gpu_peak_pct=max(util,default=None),
                vram_peak_mb=max(vram,default=None),samples=len(samples),deadline_fired=job["deadline_fired"])


def close():
    assert time()<cutoff("deadline")
    jobs={p.name:read(p) for p in sorted((OUT/"jobs").glob("*.json"))}
    assert jobs and all(j["active_after"]==0 for j in jobs.values())
    pilot=read(OUT/"pilot.json")
    form=read(OUT/"formal.json")
    result=read(OUT/"analysis.json")
    cost=read(OUT/"cost.json") if (OUT/"cost.json").exists() else {}
    expected=read(OUT/"formal-plan.json")
    assert {j["module"] for j in jobs.values() if not j["exit"]}>={"loop_scout","loop_labels","loop_analyze"}
    ids=[r["id"] for r in form["roots"]]
    assert len(ids)==len(set(ids)) and set(ids)<={x["id"] for x in expected["roots"]}
    assert set(ids).isdisjoint({r["id"] for r in pilot["roots"]})
    assert all(r["verified"]<=r["routes"] for r in form["roots"]+pilot["roots"])
    assert form["verified"]==result["verified"]
    ledgers=[p for p in sorted(OUT.iterdir()) if p.is_file() and p.name not in {"archive.json","assets.json"}]
    outputs=[read(p) for p in ledgers if p.suffix==".json"]
    reference=identity()
    a32=read(FAST/"build-compact.json")["A32"]
    native=[reference,read(SEARCH1/"build.json")["binary"],dict(path=a32["binary"],sha256=a32["sha256"])]
    refs=refs_in([*outputs,*native])
    # Include failed attempts and low-level native error streams in the external index.
    for p in sorted(RAW.rglob("*.log")):
        pinned=pin(p)
        prior=refs.setdefault(pinned["path"],pinned)
        assert prior["sha256"]==pinned["sha256"]
    def verify(ref):
        assert time()<cutoff("deadline")
        path=open_pin(ref)
        assert ("bytes" not in ref or ref["bytes"]==path.stat().st_size)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(verify,refs.values()))
    asset_file=OUT/"assets.json"
    save(asset_file,dict(frozen=native,external=[refs[k] for k in sorted(refs)]))
    reports=sorted((REPO/"docs").glob("m1-rep-14-loop-*.md"))
    jobs_sha={k:sha(OUT/"jobs"/k) for k in jobs}
    finish=datetime.now().astimezone().isoformat()
    save(OUT/"archive.json",dict(base=CLOCK["base"],finish=finish,elapsed=time()-cutoff("start"),
                    reports={p.name:sha(p) for p in reports},
                    implementation={p.name:sha(p) for p in sorted(HERE.glob("*.py"))},
                    jobs=jobs_sha,resource_use={k:job_stats(v) for k,v in jobs.items()},
                    active=sum(j["active_after"] for j in jobs.values()),
                    failed_attempts=[k for k,v in jobs.items() if v["exit"]],
                    assets_verified=len(refs),ledgers={p.name:sha(p) for p in [*ledgers,asset_file]},
                    counts=dict(planned=form["planned"],analyzed=result["completed"],
                                formal_routes=form["verified"],pilot_routes=pilot["verified"],
                                timed_routes=sum(r["verified"] for r in cost.get("passes",[])))))
    print("archive",len(refs),"fingerprints",len(jobs),"Windows Jobs, active 0",flush=True)


if __name__=="__main__":
    close()
