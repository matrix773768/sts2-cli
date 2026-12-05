"""CPU scoring with frozen native O96 and independent physical replay."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from time import perf_counter, time, sleep
import argparse
import importlib.util
import threading

import torch

from study_paths import EVAL_STEPS, FAST, HARD, LEARN, OLD, OUT, PINS, RAW, REPO, ROOMS, cutoff, pinned, read, save, sha
from checkpoints_v2 import deploy
from panel_contract import panels,key
from value_v2 import TemporalScorer

JB_SHA="04d529d7d4b78f021fae1d56ef5afc089a36ea9701e454edd0ebd4cab49c4d02"
COMPACT_SHA="eafc9c82a926c19950062d09a7b2c652681b807b6db0f18ad167103ca544ca01"


@lru_cache(maxsize=4)
def baseline(panel,arm):
    name="battle" if panel=="Hard" else "natural"
    filename="panel.json" if panel=="Hard" else "natural-panel.json"
    panel_hash=sha(HARD/filename)
    if arm=="old":
        result=read(HARD/f"{name}-O96.json")
        assert result["panel"]==panel_hash and result["arm"]=="O96" and result["definition"]["binary"]["sha256"]==COMPACT_SHA
    else:
        result=read(LEARN/f"dev-{panel}-J-B-2048-O96.json")
        ident=result["identity"]
        assert ident["panel"]==panel_hash and ident["budget"]=="O96" and ident["weight"]["sha256"]==JB_SHA
    rows={}
    for ref in result["files"]:
        pack=read(pinned(ref))
        for row in pack["records"]:
            assert row["verified"]
            k=int(row["seed"]),int(row["offset"])
            assert k not in rows
            rows[k]=row
    assert len(rows)==(1024 if panel=="Hard" else 481)
    return rows,result.get("timing",result.get("cost"))


def execute(step,stage,label,entries,model,lanes):
    from battle import force_replay, result
    from pipeline import Lane, Native, digest,p
    import pipeline
    from guard import cpu
    directory=OUT/"battle"/stage/f"{step:05}"/label
    ledger=directory/"result.json"
    if ledger.is_file():
        saved=read(ledger)
        assert saved["keys"]==[list(key(e)) for e in entries]
        return saved
    if time()+40>=cutoff("research_stop"): return None
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    lane=Lane("O96","compact")
    assert sha(lane.exe)==COMPACT_SHA
    verifier=pinned(PINS["greedy"])
    local=threading.local()
    workers=[]
    def batch(spec):
        ix,chunk=spec
        path=RAW/"battle"/stage/f"{step:05}"/label/f"{ix:03}.json.gz"
        if path.is_file():
            retained=read(path)
            assert retained["keys"]==[list(key(e)) for e in chunk]
            return retained["records"],retained["timing"]
        if not hasattr(local,"native"):
            local.native=Native(lane.exe,True);workers.append(local.native)
            local.scorer=TemporalScorer(model)
        native=local.native
        played, extras, jobs=[],[],[]
        t=perf_counter()
        timing=Counter()
        for e in chunk:
            q=dict(e["job"],open=True,search=True,transition_limit=96)
            stamp=Counter()
            def score(x):
                return local.scorer.score(x,stamp)
            w,menu,_=native.run(q,score,lane.outer,stamp)
            f,=w["settled"]
            assert f["room"]==q["room"] and f["enc"]==q["enc"] and all(
                m["stats"]["steps"]<=96 and m["stats"].get("invalid",0)==0 for m in w["search_log"])
            timing.update(stamp)
            jobs.append(q);played.append(w)
            extras.append(dict(scores=digest([(ans,vs) for _,ans,vs in menu]),
                               menus=dict(all_menus=len(w["search_log"]),all_candidates=sum(x["count"] for x in w["search_log"]))))
        timing["play_s"]=perf_counter()-t
        t=perf_counter()
        verified=force_replay(p,verifier,jobs,played)
        assert all(a["hash"]==b["hash"] for a,b in zip(verified,played,strict=True))
        output=[result(e,w,a,z) for e,w,a,z in zip(chunk,played,verified,extras,strict=True)]
        timing["proof_s"]=perf_counter()-t
        pack=dict(keys=[list(key(e)) for e in chunk],records=output,timing=dict(timing))
        save(path,pack)
        return output,dict(timing)
    rows=[]
    timing=Counter()
    now=perf_counter()
    start_cpu=cpu()
    batches=[(i//6,entries[i:i+6]) for i in range(0,len(entries),6)]
    try:
        with ThreadPoolExecutor(lanes) as pool:
            for first in range(0,len(batches),2*lanes):
                if time()+25>=cutoff("research_stop"): break
                for chunk,elapsed in pool.map(batch,batches[first:first+2*lanes]):
                    rows.extend(chunk);timing.update(elapsed)
    finally:
        for w in workers:w.close()
    if len(rows)!=len(entries):return None
    path=RAW/"battle"/stage/f"{step:05}"/label/"complete.json.gz"
    save(path,rows)
    dt=perf_counter()-now
    rec=dict(step=step,stage=stage,label=label,keys=[list(key(e)) for e in entries],
             complete=len(rows),wall=dt,battles_per_second=len(rows)/dt,
             cpu_seconds=cpu()-start_cpu,
             timing=dict(timing),records=dict(path=path.relative_to(RAW).as_posix(),sha256=sha(path)))
    save(ledger,rec)
    return rec


def summary(run):
    spec=importlib.util.spec_from_file_location("rep12i_metrics",REPO/"engine/HardBattle/metrics.py")
    metrics=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(metrics)
    measure=metrics.measure
    panel=run["label"]
    path=RAW/run["records"]["path"]
    assert sha(path)==run["records"]["sha256"]
    rows=read(path)
    results={}
    if panel=="Hard":
        parts={"Elite":[r for r in rows if r["room"]=="Elite"],"Boss":[r for r in rows if r["room"]=="Boss"],"Hard":rows}
    else:
        parts={"Ordinary":[r for r in rows if r["room"] not in ROOMS],"Natural":rows}
    for enc in sorted({r["enc"] for r in rows}):
        parts[enc]=[r for r in rows if r["enc"]==enc]
    for arm in ("old","JB"):
        ref,_=baseline(panel,arm)
        results[arm]={label:measure(items,[ref[(r["seed"],r["offset"])] for r in items],label=="Hard")
                      for label,items in parts.items() if items}
    return dict(run,compared=results)


def choose(all_):
    if not all_:return None
    eligible=[]
    for step,items in all_.items():
        r=items["Hard"]["compared"]["JB"]["Hard"]
        o=r["outcome"]
        nat=items["Natural"]["compared"]["JB"]["Ordinary"]
        if r["mean"]>0 and o["rescued"]>=o["new_deaths"] and nat["mean"]>=-.25:
            eligible.append(step)
    best=max(eligible or all_,key=lambda s:(all_[s]["Hard"]["compared"]["JB"]["Hard"]["mean"],-s))
    return dict(step=best,qualified=bool(eligible),eligible=sorted(eligible),
                rule="Hard gain over J-B, rescue >= added, ordinary gain >= -.25, earlier tie")


def run(lanes):
    torch.set_num_threads(1)
    current=panels()
    aggregate=OUT/"battle-screen.json"
    all_=read(aggregate)["points"] if aggregate.exists() else {}
    all_={int(k):v for k,v in all_.items()}
    order=(4096,8192,2048,16384,24576,32768)
    while time()+60<cutoff("research_stop"):
        next_=[s for s in order if s not in all_ and (OUT/"points"/f"{s:05}.json").exists()]
        if not next_:
            if (OUT/"training-end.json").exists():break
            sleep(5);continue
        s=next_[0]
        model=deploy(read(OUT/"points"/f"{s:05}.json"))
        collected={}
        for label,entries in current["screen"].items():
            result=execute(s,"screen",label,entries,model,lanes)
            if result is None:break
            collected[label]=summary(result)
        if len(collected)!=2:break
        all_[s]=collected
        save(aggregate,dict(points={str(k):v for k,v in all_.items()},current_best=choose(all_)))
        print("Actual screen",s,"Hard over JB",collected["Hard"]["compared"]["JB"]["Hard"]["mean"],
              "ordinary",collected["Natural"]["compared"]["JB"]["Ordinary"]["mean"],flush=True)
    best=choose(all_)
    if best is not None:
        save(OUT/"selection.json",best)
        s=best["step"]
        model=deploy(read(OUT/"points"/f"{s:05}.json"))
        full={}
        for label,entries in current["full"].items():
            result=execute(s,"full",label,entries,model,lanes)
            if result is not None:
                full[label]=summary(result)
                save(OUT/"battle-full.json",dict(step=s,panels=full))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--lanes",type=int,default=10)
    run(p.parse_args().lanes)
