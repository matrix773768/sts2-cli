"""Verify the CHANCE-1 native evidence, inputs, exact path pins, and worker drain."""
from collections import Counter
from datetime import datetime
from pathlib import Path
from time import perf_counter, time

import numpy as np

from paths1 import ASSET, FRESH, HERE, OUT, PREVIOUS, RAW, REPO, cutoff, open_pin, pin, read, save, sha
from chance_archive import references, verify
from guard import win
from runtime_audit import identity


def prior_inputs():
    refs=[]
    receipts={}
    for name in ("development-run.json","independent-r2-run.json"):
        manifest=PREVIOUS/name
        receipts[manifest.relative_to(REPO).as_posix()]=sha(manifest)
        for ref in read(manifest)["results"]:
            refs.append(ref)
            refs.extend(read(open_pin(ref))["data"].values())
    old=read(PREVIOUS/"online.json")
    parents={v["path"].rsplit("/",1)[1].split(".")[0]:v for v in old["files"]}
    for key in read(OUT/"profile-plan.json")["keys"]:
        refs.append(parents[key])
    for file in ("archive.json","external-index.json.gz","online-plan.json.gz","clock.json"):
        path=PREVIOUS/file
        receipts[path.relative_to(REPO).as_posix()]=sha(path)
    assert read(PREVIOUS/"archive.json")["external_index"]==receipts[(PREVIOUS/"external-index.json.gz").relative_to(REPO).as_posix()]
    return refs,receipts



def isolation():
    history=REPO/"experiments"
    traces=read(OUT/"source-pool.json.gz")["sources"]
    source_seeds={int(Path(x["path"]).name.split(".")[0]) for x in traces}
    trial_seeds={r["job"]["seed"] for r in read(OUT/"fresh-lock.json.gz")["entries"]}
    assert trial_seeds<=source_seeds and all(FRESH[0]<=s<sum(FRESH) for s in source_seeds)
    audited={}
    previous=set()
    def record(rel):
        path=history/rel
        audited[path.relative_to(REPO).as_posix()]=sha(path)
        return read(path)
    for rel in ("development-plan.json.gz","independent-plan.json.gz"):
        old=record("m1-rep-18-chance-0/"+rel)
        previous.update(r["job"]["seed"] for r in old["roots"]+old["representative"])
        previous.update(int(Path(r["path"]).name.split(".")[0]) for r in old.get("sources",[]))
    for rel in ("online-plan.json.gz","online-cost.json"):
        old=record("m1-rep-18-chance-0/"+rel)
        previous.update(int(Path(r["path"]).name.split(".")[0]) for r in old["sources"])
    for f in ("panel.json","natural-panel.json"):
        d=record("m1-rep-12i-hard/"+f)
        previous.update(e["job"]["seed"] for rows in d["panels"].values() for e in rows)
    jb=record("m1-rep-12j-hard-learn/first/train-source-progress.json")
    for ref in jb["sources"]:
        first=int(Path(ref["path"]).name.split(".")[0])
        previous.update(range(first,first+8))
    priors=record("m1-rep-18-chance-0/seed-disjoint.json")["named_history_ranges"]
    baseline=record("m1-rep-12a/protocol.json")["worlds"]
    for role,v in baseline.items():
        if isinstance(v,list):
            priors["rep12a-"+role]=[v[0],v[-1]-v[0]+1]
        else:
            previous.add(v)
    extend=record("m1-rep-12a/train-extension.json")
    priors["rep12a-extended-train"]=[extend["first"],extend["end_exclusive"]-extend["first"]]
    b40_route=record("m1-rep-17-capacity-1e/first/act1-route-plan.json")
    previous.update(b40_route["seeds"])
    old_cache=record("m1-rep-12-temp-2b/first/cache-index.json")
    folder=ASSET/"experiment-logs/rep12-temp-2b/first"
    for shard in old_cache["files"]:
        with np.load(folder/shard["file"],allow_pickle=False) as f:
            previous.update(np.unique(f["meta"][:,2]).tolist())
    ordinary=record("m1-rep-17-capacity-1e/first/ordinary-freeze.json")
    for shard in ordinary["files"]:
        with np.load(open_pin(shard),allow_pickle=False) as f:
            previous.update(np.unique(f["meta"][:,2]).tolist())
    assert not source_seeds.intersection(previous)
    assert all(not any(start<=s<start+n for s in source_seeds) for start,n in priors.values())
    data=dict(fresh_sources=len(source_seeds),trial_worlds=len(trial_seeds),previous_exact=len(previous),
              excluded_ranges=priors,source_sha=sha(OUT/"source-pool.json.gz"),history=audited)
    save(OUT/"isolation.json",data)
    return data

def assertions():
    history=read(OUT/"historical.json")
    for scope,n,full in (("development",128,15520),("previous_independent",256,31136)):
        expected=history[scope]["audit"]
        assert expected["roots"]==n and expected["short"]==n*96 and expected["full"]==full
    smoke=read(OUT/"smoke-r2.json")["pairs"]
    parity=read(OUT/"profile.json")["pairs"]
    assert smoke["verified"] and parity["verified"] and parity["max_quote_difference"]==0
    assert parity["nonzero_quote_checks"]==0 and parity["counts"]["actual_fights"]==72
    independent=read(OUT/"independent.json")
    factor=read(OUT/"combination.json")
    measured=read(OUT/"actual-analysis.json")
    assert not independent["failures"] and not factor["failures"]
    assert independent["attempted"]==independent["target"]==1536
    assert factor["attempted"]==factor["target"]==1024
    assert measured["paired"]==1536 and measured["combination"]["Hard"]["paired"]==1024
    assert measured["coverage"]==dict(unpaired=0,undispatched=0)
    assert read(OUT/"terminal-pressure.json")["arms"]["B0"]["longest_delay"]>=32
    assert read(OUT/"terminal-pressure.json")["arms"]["B1"]["longest_delay"]>=32
    for j in ("cost","random","active-draw","performance","batch-c-probe"):
        assert (OUT/f"{j}.json").is_file(),j
    cost=read(OUT/"cost.json")
    assert cost["attempted"]==cost["target"]==1536 and not cost["failures"]
    random=read(OUT/"random.json")
    assert random["verified"]==random["attempted"]==random["planned"]
    draw=read(OUT/"active-draw.json")
    assert draw["verified"]==draw["attempted"]==draw["planned"]==3
    perf=read(OUT/"performance.json")
    assert perf["counts"]["fights"]==perf["planned"] and perf["numeric_max"]==0
    return dict(historical_short=36864,historical_full=46656,exact_probe=parity["counts"],
                independent=independent["target"],combination=factor["target"],cost=cost["target"],
                random=random["verified"],active_draw=draw["verified"],speed=perf["counts"])


def main():
    start=perf_counter()
    assert time()<cutoff("absolute")
    checks=assertions()
    overlaps=isolation()
    external,old=prior_inputs()
    records=[]
    for path in sorted((OUT/"jobs").glob("*.json")):
        j=read(path)
        assert j["active_after"]==0 and not j["deadline_fired"] and not j["forced"],path
        assert win.process_identity(j["pid"])!=j["process_identity"],path
        fields=("module","args","pid","process_identity","exit","forced","active_after",
                "active_before_drain","deadline_fired","cpu","peak_mb","start","stop","deadline")
        raw_log=pin(RAW/j["log"])
        external.append(raw_log)
        records.append(dict(**{x:j[x] for x in fields},receipt=path.relative_to(REPO).as_posix(),
                            sha256=sha(path),log=raw_log))
    assert not [p for p in RAW.iterdir() if p.is_dir() and p.name.startswith("tmp")]
    docs=[REPO/"docs"/f"m1-rep-18-chance-1-{suffix}.md" for suffix in ("contract","results")]
    local=[p for p in sorted(OUT.iterdir()) if p.is_file() and p.name not in ("external-index.json.gz","archive.json")]
    for path in local:
        if path.name.endswith((".json",".json.gz")):
            external.extend(references(read(path)))
    external.extend(references(identity()))
    checked=verify(external)
    for path in sorted(RAW.rglob("*.json.gz")):
        ref=pin(path)
        if ref["path"] in checked:
            assert checked[ref["path"]]["sha256"]==ref["sha256"]
        checked[ref["path"]]=ref
    index=OUT/"external-index.json.gz"
    save(index,sorted(checked.values(),key=lambda r:r["path"]))
    workspace=local+docs+[index]+[p for p in sorted(HERE.iterdir()) if p.is_file()]
    out=dict(archived=datetime.now().astimezone().isoformat(),windows_jobs=records,drained=True,
             phases=Counter(j["module"] for j in records),cpu_s=sum(j["cpu"] for j in records),
             peak_job_mb=max(j["peak_mb"] for j in records),model_updates=0,validation=checks,data_isolation=overlaps,
             prior_contracts=old,workspace={k.relative_to(REPO).as_posix():sha(k) for k in workspace},
             external=len(checked),external_index=sha(index),recheck_wall_s=perf_counter()-start,
             sha_bytes=sum(r.get("bytes",0) for r in checked.values()))
    save(OUT/"archive.json",out)
    print("archive verified",len(records),"drained jobs",len(checked),"external pins",round(out["recheck_wall_s"],1),"s",flush=True)

if __name__=="__main__":
    main()
