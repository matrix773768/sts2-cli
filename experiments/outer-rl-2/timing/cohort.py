"""Controlled scheduling comparison within the same immutable Windows guard."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import rl2_env
from rl2_env import JOB,read,save,pin
from collections import Counter
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from time import perf_counter
import os

def worker(folder):
    from continuations import family
    from rl2_timing import initialize
    if "old" in folder.name:
        from continuations import initialize
    lanes=16 if folder.name.endswith('16') else 12
    optimized=folder.name.startswith(('perf-reuse','perf-repeat','perf-mek'))
    os.environ['TP2_MODE']='MEK' if optimized else 'R'
    plan = read(folder/"plan.json")
    seeds = iter(plan["seeds"])
    active = set()
    results = []
    started = perf_counter()
    with ProcessPoolExecutor(max_workers=lanes,initializer=initialize,initargs=(plan["spec"],)) as workers:
        while True:
            while len(active)<lanes and not (folder/"stop.json").exists():
                seed = next(seeds,None)
                if seed is None:
                    break
                active.add(workers.submit(family,seed))
            if not active:
                break
            done,active = wait(active,return_when=FIRST_COMPLETED)
            results.extend(task.result() for task in done)
    assert sorted(r["seed"] for r in results)==plan["seeds"]
    stats = Counter(k for r in results for k in r["status"])
    save(folder/"result.json",dict(plan=pin(folder/"plan.json"),families=len(results),status=stats,
        full=sum(r["full"] for r in results),effective=sum(r["effective"] for r in results),
        bytes=sum(r["file"]["bytes"] for r in results),wall_s=perf_counter()-started,
        proof_s=sum(r["proof_s"] for r in results)))



if __name__=="__main__":
    assert sys.argv[1]=="--worker" and sys.argv[2].startswith("perf-")
    worker(JOB/"panels"/sys.argv[2])
