"""Resume at immutable per-world FULL receipts, with bounded in-flight production."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
import os
from pathlib import Path
from time import perf_counter

from rl_natural import HERE, JOB, initialize, initialize_checkpoint, pin, read, run, save
from rl_lock import exclusive


def worker(name):
    out=JOB/"panels"/name
    plan=read(out/"plan.json")
    todo=iter(plan["seeds"])
    active=set()
    results=[]
    tick=perf_counter()
    with ProcessPoolExecutor(max_workers=plan["workers"],initializer=initialize,initargs=(plan["spec"],)) as pool:
        working=True
        while working or active:
            if (out/"stop.json").exists():
                working=False
            while working and len(active)<plan["workers"]:
                seed=next(todo,None)
                if seed is None:
                    working=False
                    break
                active.add(pool.submit(run,seed))
            if active:
                done,active=wait(active,return_when=FIRST_COMPLETED)
                for task in done:
                    results.append(task.result())
    assert len(results)==len(plan["seeds"])
    save(out/"result.json",dict(n=len(results),resolved=sum(r["resolved"] for r in results),
         full=sum(r["full"] for r in results),bytes=sum(r["file"]["bytes"] for r in results),
         proof_s=sum(r["proof_s"] for r in results),wall_s=perf_counter()-tick,plan=pin(out/"plan.json")))


def supervise(args):
    from monitoring import SystemMonitor
    import guard
    out=JOB/"panels"/args.name
    out.mkdir(parents=True,exist_ok=True)
    ckpt=initialize_checkpoint() if args.ckpt=="init" else pin(JOB/"checkpoints"/(args.ckpt+".pt"))
    plan=dict(spec=dict(block=args.name,mode=args.mode,checkpoint=ckpt),workers=args.workers,
              seeds=list(range(args.seed,args.seed+args.count)))
    path=out/"plan.json"
    if path.exists():
        assert read(path)==plan
    else:
        save(path,plan)
    if (out/"result.json").exists():
        return 0
    monitor=SystemMonitor()
    resolved_by_path={}
    closed=[read(p) for p in (JOB/"panels").glob("*/result.json")]
    closed_unresolved=sum(row["full"]-row["resolved"] for row in closed)
    def resources(path,gpu=False):
        data=monitor.sample()
        # Account for build, raw proofs, transient native outputs and optimizer states.
        size=0
        full=0
        for base,_,files in os.walk(JOB):
            for name in files:
                try:
                    size+=os.stat(os.path.join(base,name)).st_size
                except FileNotFoundError:
                    pass
                if name.endswith(".receipt.json"):
                    full+=1
                    if base==str(out) and name not in resolved_by_path:
                        resolved_by_path[name]=read(Path(base)/name)["resolved"]
        data.update(tree_bytes=size,full_receipts=full,
                    effective_full=full-closed_unresolved-sum(not v for v in resolved_by_path.values()))
        if data["free_bytes"]<180_000_000_000 and not (JOB/"storage-warning.json").exists():
            save(JOB/"storage-warning.json",dict(free=data["free_bytes"],block=args.name))
        if size>9_000_000_000 or data["free_bytes"]<150_000_000_000 or (data["power"] or {}).get("ac")!=1:
            if not (out/"stop.json").exists():
                save(out/"stop.json",dict(size=size,free=data["free_bytes"],power=data["power"]))
        return data
    guard.HERE,guard.OUT,guard.RAW=HERE,out,out
    guard.win.resources=resources
    os.environ.update(FAST1_DEADLINE=read(JOB/"start.json")["deadline"],TP8_ARM="o96",TP8_AUDIT="1",
                      TP71_TRACE="",TP71_QUEUE="0",TP6_MODE="reference",PYTHONDONTWRITEBYTECODE="1")
    try:
        if resources(out)["free_bytes"] < 180_000_000_000:
            print("C drive below 180 GB",flush=True)
        assert not (out/"stop.json").exists()
        return guard.supervise("block",["--worker",args.name])
    finally:
        monitor.close()


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("name")
    cli.add_argument("--worker",action="store_true")
    cli.add_argument("--seed",type=int)
    cli.add_argument("--count",type=int)
    cli.add_argument("--mode",choices=("legacy","off","sample","greedy","route-residual"))
    cli.add_argument("--ckpt",default="init")
    cli.add_argument("--workers",type=int,default=12)
    args=cli.parse_args()
    if args.worker:
        worker(args.name)
    else:
        assert args.count>0 and 1<=args.workers<=12
        with exclusive("panel-"+args.name):
            raise SystemExit(supervise(args))
