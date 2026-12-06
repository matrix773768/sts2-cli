"""Use spare host capacity on the predetermined far end of the frozen roster."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter, time
import sys

from scale_portfolio_paths import DRAWS, OUT, cutoff, read, save
from scale_portfolio_run import execute, start, tasks_for

WORKERS=6
ASSIGNED_ROOTS=18
RESERVATION_MARGIN=12


def run(tag="tail"):
    assert tag in ("tail","reserve","bridge")
    root_plan=read(OUT/"root-plan.json")
    roots=root_plan["roots"]
    if tag=="tail":
        start_from=len(roots)-ASSIGNED_ROOTS
        count,stop_count,workers=ASSIGNED_ROOTS,start_from-RESERVATION_MARGIN,WORKERS
    else:
        assert len(roots)==120, "additional ranges belong to the frozen 120-root plan"
        start_from,count,stop_count,workers=(72,18,66,4) if tag=="reserve" else (60,12,55,6)
    public=read(OUT/"public-gate.json")["roots"]
    reserved=roots[start_from:start_from+count]
    if tag in ("tail","bridge"):
        reserved=reserved[::-1]
    assert len(reserved)==count
    save(OUT/f"{tag}-plan.json",dict(workers=workers,roots=[r["id"] for r in reserved],
         stop_primary_count=stop_count,deadline_epoch=cutoff(tag),
         cause="formal route rate lagged the preflight projection while whole-host CPU had spare capacity"))
    started=perf_counter()
    files=[]
    finished=[]
    totals=Counter()
    stopped={}
    bad={}
    with ProcessPoolExecutor(workers,initializer=start) as pool:
        for root in reserved:
            current=read(OUT/"condition-index.json")
            if ((OUT/f"{tag}-stop.flag").exists() or len(current["attempted_roots"])>=stop_count
                    or time()+75>=cutoff(tag)):
                break
            globally_stopped=set(current["termination_stops"])|set(stopped)
            active=[q for q in tasks_for("formal",root,public[root["id"]],DRAWS) if q[2] not in globally_stopped]
            for task,(ref,count) in zip(active,pool.map(execute,active,chunksize=1),strict=True):
                files.append(ref)
                totals.update(count)
                name=task[2]
                if count["unverified:Truncated"] or count["unverified:Unresolved"]:
                    hits=bad.setdefault(name,set())
                    hits.add(root["id"])
                    if len(hits)>=2:
                        stopped[name]=sorted(hits)
            finished.append(root["id"])
            wall=perf_counter()-started
            save(OUT/f"{tag}-index.json",dict(totals=totals,files=files,attempted_roots=finished,
                 elapsed=wall,termination_stops=stopped))
            print(len(finished),len(reserved),sum(totals.values()),f"{sum(totals.values())/wall:.2f}/s",flush=True)


if __name__=="__main__":
    run(*(sys.argv[1:]))
