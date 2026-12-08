"""Recheck external files, frozen source separation, model assets, and drained Windows jobs."""
from collections import Counter
from datetime import datetime
from pathlib import Path
from time import perf_counter, time

import numpy as np

from chance_design import FRESH, ONLINE, sample
from chance_paths import ASSET, HERE, OUT, RAW, REPO, cutoff, open_pin, pin, read, save, sha
from runtime_audit import identity
from guard import win


def entrance_worlds(file):
    data=read(file)
    if "panels" not in data:
        return set()
    return {x["job"]["seed"] for rows in data["panels"].values() for x in rows}


def domains():
    dev_file=OUT/"development-plan.json.gz"
    independent_file=OUT/"independent-plan.json.gz"
    dev=read(dev_file)
    independent=read(independent_file)
    used={r["job"]["seed"] for r in independent["roots"]}|{int(Path(x["path"]).stem.split(".")[0])
                                                          for x in independent["sources"]}
    assert used & {r["job"]["seed"] for r in dev["roots"]+dev["representative"]}==set()
    assert all(FRESH[0]<=s<sum(FRESH) for s in used)
    planned=dev["roots"]+independent["roots"]
    keys=[sample(r,role,i) for r in planned for role in ("short-and-select","label-holdout") for i in range(32)]
    assert len(set(keys))==len(keys)
    sources=[dev_file,independent_file]
    history=REPO/"experiments"
    previous=set()
    for filename in ("m1-rep-12i-hard/panel.json","m1-rep-12i-hard/natural-panel.json"):
        file=history/filename
        previous|=entrance_worlds(file)
        sources.append(file)
    for name in ("m1-rep-17-capacity-1/first/source-freeze.json",
                 "m1-rep-17-capacity-1e/first/sources-freeze.json"):
        sources.append(history/name)
    cap1=read(sources[-2])["spans"]
    cap1e=read(sources[-1])
    ranges={**cap1,"E-train":cap1e["fresh"],**{f"E-{k}":v for k,v in cap1e["independent"].items()}}
    for role,span in ranges.items():
        assert not [x for x in used if span[0]<=x<sum(span)],role
    path=history/"m1-rep-17-capacity-1e/first/act1-route-plan.json"
    previous.update(read(path)["seeds"])
    sources.append(path)
    path=history/"m1-rep-12j-hard-learn/first/train-source-progress.json"
    sources.append(path)
    for source in read(path)["sources"]:
        seed=int(Path(source["path"]).name.split(".")[0])
        previous.update(range(seed,seed+8))
    path=history/"m1-rep-12-temp-2b/first/cache-index.json"
    sources.append(path)
    cache=ASSET/"experiment-logs/rep12-temp-2b/first"
    for shard in read(path)["files"]:
        with np.load(cache/shard["file"],allow_pickle=False) as data:
            previous.update(np.unique(data["meta"][:,2]).tolist())
    assert not (used & previous)
    extra=set()
    for file in (OUT/"shadow.json",OUT/"online-plan.json.gz"):
        if file.is_file():
            sources.append(file)
            data=read(file)
            if file.name=="shadow.json":
                extra.update(int(Path(ref["path"]).name.split(".")[0]) for ref in data["files"])
            else:
                extra.update(r["job"]["seed"] for r in data["entries"])
                extra.update(int(Path(ref["path"]).name.split(".")[0]) for ref in data["sources"])
    pilot=OUT/"online-cost.json"
    if pilot.is_file():
        sources.append(pilot)
        cost_seeds={int(Path(r["path"]).name.split(".")[0]) for r in read(pilot)["sources"]}
        assert not (cost_seeds & (extra|used|previous))
        assert all(ONLINE[0]<=s<sum(ONLINE) for s in cost_seeds)
    assert not (extra & (used|previous))
    assert all(ONLINE[0]<=s<sum(ONLINE) for s in extra)
    assert all(not [x for x in extra if span[0]<=x<sum(span)] for span in ranges.values())
    return dict(independent_worlds=len(used),prospective_actual_worlds=len(extra),named_historical_worlds=len(previous),
                named_history_ranges=ranges,unique_planned_keys=len(keys),sha256={p.relative_to(REPO).as_posix():sha(p) for p in sources})


def references(value):
    if isinstance(value,dict):
        candidate=value.get("path")
        if isinstance(candidate,str) and candidate.startswith(("engine-builds/","experiment-logs/","checkpoints/")) and "sha256" in value:
            yield {"path":candidate,"sha256":value["sha256"],**({"bytes":value["bytes"]} if "bytes" in value else {})}
        for child in value.values():
            yield from references(child)
    elif isinstance(value,list):
        for child in value:
            yield from references(child)


def verify(refs):
    checked={}
    for r in refs:
        path=r["path"]
        if path not in checked:
            q=open_pin(r)
            if "bytes" in r:
                assert q.stat().st_size==r["bytes"],path
            checked[path]=r
        else:
            assert checked[path]["sha256"]==r["sha256"],path
    return checked


def archive():
    start=perf_counter()
    assert time()<cutoff("absolute")
    div=domains()
    save(OUT/"seed-disjoint.json",div)
    jobs=[]
    raw=[]
    for path in sorted((OUT/"jobs").glob("*.json")):
        x=read(path)
        assert x["active_after"]==0 and win.process_identity(x["pid"])!=x["process_identity"],path
        fields=("module","args","pid","process_identity","exit","forced","active_after","active_before_drain",
                "deadline_fired","cpu","peak_mb","start","stop","deadline")
        jobs.append(dict(**{k:x[k] for k in fields},receipt=path.relative_to(REPO).as_posix(),
                         sha256=sha(path),log=pin(RAW/x["log"])))
        raw.append(jobs[-1]["log"])
    for path in sorted(RAW.rglob("*.json.gz")):
        raw.append(pin(path))
    leftovers=[f for f in RAW.iterdir() if f.is_dir() and f.name.startswith("tmp")]
    assert not leftovers,leftovers
    sidecars=[p for p in sorted(OUT.iterdir()) if p.is_file() and p.name!="archive.json"]
    links=[]
    for p_ in sidecars:
        if p_.name.endswith((".json",".json.gz")):
            links.extend(references(read(p_)))
    links+=list(references(identity()))
    model=REPO/"experiments/m1-rep-17-capacity-1e/first/act1-route-policy.json"
    links+=list(references(read(model)))
    linked=verify(links)
    for r in raw:
        if r["path"] in linked:
            assert r["sha256"]==linked[r["path"]]["sha256"],r["path"]
        else:
            # pin re-read the sealed bytes above.
            linked[r["path"]]=r
    refs=sorted(linked.values(),key=lambda x:x["path"])
    index=OUT/"external-index.json.gz"
    save(index,refs)
    sidecars=[p for p in sidecars if p!=index]+[index]
    workspace={p.relative_to(REPO).as_posix():sha(p) for p in sidecars}
    workspace.update({p.relative_to(REPO).as_posix():sha(p) for p in sorted(HERE.iterdir()) if p.is_file()})
    for stem in ("contract","results"):
        doc=REPO/"docs"/f"m1-rep-18-chance-0-{stem}.md"
        workspace[doc.relative_to(REPO).as_posix()]=sha(doc)
    out=dict(archived=datetime.now().astimezone().isoformat(),clock=read(OUT/"clock.json"),
             seed_audit=div,workspace=workspace,external_index=sha(index),external=len(refs),
             tracked_external_bytes=sum(x.get("bytes",0) for x in refs),jobs=jobs,
             cpu_s=sum(j["cpu"] for j in jobs),peak_job_mb=max(j["peak_mb"] for j in jobs),
             phases=Counter(j["module"] for j in jobs),all_drained=True,
             training_updates=0,archive_wall_s=perf_counter()-start)
    save(OUT/"archive.json",out)
    print("archive",len(jobs),len(refs),len(workspace),round(out["archive_wall_s"],1),flush=True)


if __name__=="__main__":
    archive()
