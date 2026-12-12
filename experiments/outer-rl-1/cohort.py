"""Atomically publish complete families under the repository's Windows Job guard."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
import os
from time import perf_counter

from orl_job import HERE, JOB, END, exclusive, pin, read, save


def worker(folder):
    from continuations import family, initialize
    plan = read(folder/"plan.json")
    seeds = iter(plan["seeds"])
    active = set()
    results = []
    started = perf_counter()
    with ProcessPoolExecutor(max_workers=12,initializer=initialize,initargs=(plan["spec"],)) as workers:
        while True:
            while len(active)<12 and not (folder/"stop.json").exists():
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


def supervise(name,first,count,mode="eval",model=None,roots=(),depth=11,width=1):
    import guard
    from monitoring import SystemMonitor
    folder = JOB/"panels"/name
    spec = dict(name=name,mode=mode,model=pin(JOB/"models"/(model+".json")) if model else None,
                roots=list(roots),width=width,depth=depth)
    plan = dict(spec=spec,seeds=list(range(first,first+count)))
    path = folder/"plan.json"
    with exclusive("block-"+name):
        if path.exists():
            assert read(path)==plan
        else:
            save(path,plan)
        if (folder/"result.json").exists():
            return read(folder/"result.json")
        assert not (folder/"stop.json").exists()
        monitor = SystemMonitor()
        previous = [read(p) for p in (JOB/"panels").glob("*/result.json")]
        history = sum(r["bytes"] for r in previous)
        receipts = {}
        def resources(path,gpu=False):
            data = monitor.sample()
            for entry in folder.glob("*.receipt.json"):
                if entry.name not in receipts:
                    receipts[entry.name] = read(entry)
            size = history + sum(r["file"]["bytes"] for r in receipts.values())
            data.update(compressed_bytes=size,full=sum(r["full"] for r in receipts.values()),
                        effective=sum(r["effective"] for r in receipts.values()))
            free = data["free_bytes"]
            if free<180_000_000_000 and not (JOB/"warning.json").exists():
                save(JOB/"warning.json",dict(name=name,free=free))
            if free<150_000_000_000 or size>8_850_000_000 or (data["power"] or {}).get("ac")!=1:
                save(folder/"stop.json",dict(free=free,size=size,power=data["power"]))
            return data
        guard.HERE,guard.OUT,guard.RAW = HERE,folder,folder
        guard.win.resources = resources
        os.environ.update(FAST1_DEADLINE=END.isoformat(),TP8_ARM="o96",TP8_AUDIT="1",
            TP71_TRACE="",TP71_QUEUE="0",TP6_MODE="reference",PYTHONDONTWRITEBYTECODE="1")
        try:
            resources(folder)
            assert not (folder/"stop.json").exists()
            if guard.supervise("cohort",["--worker",name]):
                raise RuntimeError(name)
        finally:
            monitor.close()
        result = read(folder/"result.json")
        print(name,result["status"],round(result["wall_s"]),result["bytes"],flush=True)
        return result


if __name__=="__main__":
    cli = ArgumentParser()
    cli.add_argument("--worker")
    cli.add_argument("--pilot",type=int)
    args = cli.parse_args()
    if args.worker:
        worker(JOB/"panels"/args.worker)
    elif args.pilot:
        supervise("pilot"+str(args.pilot),4201000000,args.pilot,"pilot",
                  roots=("route","card","rest","smith"),width=2)
