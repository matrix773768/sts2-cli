"""Pool entry point for the original Windows supervisor, with durable receipts."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from resume_job import JOB,read,save,pin,os,active
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from collections import Counter
from time import perf_counter


def initialize(spec):
    if spec["roots"] or (spec["model"] and read(JOB/"models"/Path(spec["model"]["path"]).name).get("method")=="credit"):
        from credit import setup
        setup(spec)
    else:
        from agent3 import initialize as init
        init(spec)


def durable(seed):
    from continuations import family
    row=family(seed)
    target=JOB.parents[2]/row["file"]["path"]
    for path in (target,target.parent/f"{seed}.receipt.json"):
        with path.open("r+b") as f:
            os.fsync(f.fileno())
    return row


def worker(folder):
    active()
    os.environ["TP2_MODE"]="MEK"
    plan=read(folder/"plan.json")
    pool_size=14
    seeds=iter(plan["seeds"])
    pending=set()
    rows=[]
    start=perf_counter()
    with ProcessPoolExecutor(max_workers=pool_size,initializer=initialize,initargs=(plan["spec"],)) as workers:
        while True:
            while len(pending)<pool_size and not (folder/"stop.json").exists():
                seed=next(seeds,None)
                if seed is None:
                    break
                pending.add(workers.submit(durable,seed))
            if not pending:
                break
            done,pending=wait(pending,return_when=FIRST_COMPLETED)
            rows.extend(t.result() for t in done)
    assert sorted(r["seed"] for r in rows)==plan["seeds"]
    save(folder/"result.json",dict(plan=pin(folder/"plan.json"),families=len(rows),
        status=Counter(k for r in rows for k in r["status"]),full=sum(r["full"] for r in rows),
        effective=sum(r["effective"] for r in rows),bytes=sum(r["file"]["bytes"] for r in rows),
        wall_s=perf_counter()-start,proof_s=sum(r["proof_s"] for r in rows),workers=pool_size))


if __name__=="__main__":
    assert sys.argv[1]=="--worker"
    worker(JOB/"panels"/sys.argv[2])
