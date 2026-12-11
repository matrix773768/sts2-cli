"""Common-backend natural double-act test under a monitored Windows Job."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from hashlib import sha256
from multiprocessing import get_context
from multiprocessing.util import Finalize
import os
from pathlib import Path
import shutil
from time import perf_counter, process_time_ns
from traceback import format_exc

from tp8_validate import p, validate_policy, without_times
from tp8_build import ASSET, CAP, DISPATCH_END, FLOOR, HERE, POLICY, ROOT, open_pin, pin, read, save
from tp8_run import ARMS
from act2_play import ARMS as VARIANTS, BoundaryReplay, Lab
from rank_rollout import summarize
from affinity_run import Written
from monitoring import SystemMonitor, own_account
from rank_native import write_gzip

STOCK=ASSET/"experiment-logs/rep22-act2-0/native-v3/artifact.json"
LAB=None
SPEC=None
LANE=None
OUT=None


def close():
    global LAB
    if LAB is not None:
        lab,LAB=LAB,None
        lab.close()


def initialize(plan,out,next_lane):
    global SPEC,OUT,LANE
    SPEC,OUT=plan,Path(out)
    with next_lane.get_lock():
        LANE=next_lane.value
        next_lane.value+=1
    p.torch.set_num_threads(1)
    Finalize(None,close,exitpriority=100)


def laboratory():
    global LAB
    if LAB is None:
        home=OUT/"tmp"/f"lane-{LANE:02}"
        home.mkdir(parents=True,exist_ok=True)
        LAB=Lab(home,open_pin(SPEC["collector"]),open_pin(SPEC["proof"]))
        LAB.boundary_proof.close()
        LAB.boundary_proof=BoundaryReplay(open_pin(SPEC["boundary"]),True)
    return LAB


def all_cpu(lab):
    records={}
    for name in ("bridge","act_proof","proof","outer_proof","boundary_proof"):
        proc=getattr(lab,name).proc
        if proc is not None:
            ns,_=own_account(proc._handle)
            records[proc.pid]=ns
    return records


def first_act(world, data):
    marks=world["act2_milestones"]
    stop=marks["act2_ready"]["step"] if marks["act2_ready"] else world["steps"]
    facts=dict(tape=world["tape"][:stop],milestones={k:marks[k] for k in ("boss1","act2_open","act2_ready")})
    for key in ("search_log","ov_fights","rows"):
        facts[key]=[r for r in world[key] if r["step"]<stop]
    for key in ("b_receipts","c_receipts"):
        facts[key]=[r for r in data[key] if r["step"]<stop]
    facts["settled"]=[r for r in world["settled"] if r["entry_step"]<stop]
    return sha256(p.orjson.dumps(without_times(facts),option=p.orjson.OPT_SORT_KEYS)).hexdigest()


def check_search(record, arm):
    world,data=record["world"],record["result"]
    tape=world["tape"]
    entries={r["step"]:r for r in world["ov_fights"]}
    metrics=Counter()
    for fight in world["settled"]:
        start=fight["entry_step"]
        end=start+len(fight["actions"])
        source=entries[start]
        tiers={"Elite":"E","Boss":"Boss"}
        subset={k:[r for r in values if start<=r["step"]<end] for k,values in (
            ("queries",world["search_log"]),("conditional_B",data["b_receipts"]),("conditional_C",data["c_receipts"]))}
        short=sum(s["verified"] for ch in ("conditional_B","conditional_C") for q in subset[ch] for s in q["samples"])
        fake=dict(query={},seed=record["seed"],actions=tape,verified=True,invalid=False,
                  fight={"entry_step":0},entry={"room":fight["room"]},short_verified=short)|subset
        body=dict(proof=fake,search_offers=[r for r in world["tp8_offers"] if start<=r["step"]<end])
        meta=dict(act=source["entry"]["act"],tier=tiers.get(fight["room"],"N"))
        metrics.update(validate_policy(meta,body,arm))
    counts=record["proof"]["counts"]
    assert counts.get("b_passed",0)+counts.get("c_passed",0)==metrics["b_verified"]+metrics["c_verified"]
    return dict(metrics)


def run(seed):
    if (OUT/"stop.json").exists() or shutil.disk_usage(OUT).free<FLOOR:
        return None
    start=perf_counter()
    error=None
    record=None
    for attempt in (1,2):
        try:
            lab=laboratory()
            before=all_cpu(lab)
            host=process_time_ns()
            record=lab.cross_act(seed,VARIANTS["Legacy-A2"],chance=True,match_legacy=False)
            assert record["verified"] and record["status"] in ("Death","Boss2Clear"), record.get("error",record["status"])
            record["result"].pop("world",None)
            search=check_search(record,SPEC["arm"])
            metrics=summarize(record)|{f"search/{k}":v for k,v in search.items()}
            after=all_cpu(lab)
            host=process_time_ns()-host
            metrics.update(host_cpu_ns=host,native_and_proof_cpu_ns=sum(v-before.get(pid,0) for pid,v in after.items()))
            metrics["total_cpu_ns"]=metrics["host_cpu_ns"]+metrics["native_and_proof_cpu_ns"]
            parity=first_act(record["world"],record["result"])
            out=OUT/"worlds"/f"{seed}.json.gz"
            write_gzip(out,record)
            receipt=dict(seed=seed,attempt=attempt,seconds=perf_counter()-start,file=pin(out),metrics=metrics,act1=parity)
            with (OUT/f"lane-{LANE:02}.jsonl").open("ab",buffering=0) as log:
                log.write(p.orjson.dumps(receipt)+b"\n")
            return receipt
        except (RuntimeError,AssertionError,KeyError,ValueError,OSError):
            error=format_exc()
            write_gzip(OUT/"worlds"/f"error-{seed}-{attempt}.json.gz",dict(seed=seed,error=error,record=record))
            close()
    return dict(seed=seed,error=error,seconds=perf_counter()-start)


def worker():
    out=Path(os.environ["THROUGHPUT_OUTPUT"])
    plan=read(out/"plan.json")
    ctx=get_context("spawn")
    tick=perf_counter()
    results=[]
    with ProcessPoolExecutor(max_workers=plan["workers"],mp_context=ctx,initializer=initialize,
                             initargs=(plan,out,ctx.Value("i",0))) as pool:
        for row in pool.map(run,plan["seeds"],chunksize=1):
            if row is not None:
                results.append(row)
                if len(results)%32==0:
                    print(plan["arm"],len(results),"processed",round(perf_counter()-tick),"seconds",flush=True)
    save(out/"result.json",dict(records=results,full=sum("file" in row for row in results),expected=len(plan["seeds"]),
        wall_s=perf_counter()-tick,plan=pin(out/"plan.json")))


def supervise(args):
    import guard

    free=shutil.disk_usage(ASSET).free
    assert free>=FLOOR+CAP
    if free<180_000_000_000:
        print("C drive below warning threshold",flush=True)
    assert args.job.isascii() and args.job.replace("-","").isalnum() and args.build.isascii() and args.build.replace("-","").isalnum()
    assert args.arm in ARMS and 1<=args.count<=512 and 1<=args.workers<=12
    run=ROOT/args.job
    (run/"tmp").mkdir(parents=True,exist_ok=False)
    (run/"worlds").mkdir()
    collector=read(ROOT/args.build/"artifact.json")["binary"]
    upstream=read(STOCK)
    ids=[collector,upstream["act2_proof"]["binary"],upstream["binary"]]
    for ref in ids:
        open_pin(ref)
    begin=4080800000 if not args.smoke else 4080800900
    seeds=list(range(begin,begin+args.count))
    prior=sum(int(read(f)["bytes"]) for f in ROOT.glob("*/resources.json"))
    assert prior+700_000_000+args.count*700_000<CAP
    plan=dict(arm=args.arm,seeds=seeds,policy=sha256(POLICY.read_bytes()).hexdigest(),collector=ids[0],proof=ids[1],boundary=ids[2],workers=args.workers)
    save(run/"plan.json",plan)
    env=dict(THROUGHPUT_OUTPUT=str(run),FAST1_DEADLINE=args.deadline.isoformat(),TMP=str(run/"tmp"),TEMP=str(run/"tmp"),
             PYTHONDONTWRITEBYTECODE="1",TP8_ARM=args.arm,TP8_AUDIT="1",TP71_TRACE="",TP71_QUEUE="0",TP6_MODE="reference")
    os.environ.update(env)
    guard.HERE,guard.OUT,guard.RAW=HERE,run,run
    monitor=SystemMonitor()
    written=Written(run,args.workers)
    save(run/"environment.json",monitor.inventory())
    save(run/"launch.json",dict(job=args.job,arguments=[args.job,args.arm],cases=len(seeds),free=free,workers=args.workers,
        start=datetime.now(args.deadline.tzinfo).isoformat(),supervisor=guard.win.process_identity(os.getpid())))

    def observe(path,gpu=False):
        values=monitor.sample()
        written.update()
        values["published_receipts"]=written.cases
        values["tree_bytes"]=prior+700_000_000+written.bytes
        if (values["free_bytes"]<FLOOR or values["tree_bytes"]>=CAP-120_000_000) and not (run/"stop.json").exists():
            save(run/"stop.json",dict(free=values["free_bytes"],ledger_bytes=values["tree_bytes"]))
        return values

    guard.win.resources=observe
    try:
        return guard.supervise("tp8_natural_run",["--worker"])
    finally:
        monitor.close()
        written.update()
        save(run/"resources.json",dict(bytes=written.bytes,cases=written.cases,prior=prior+700_000_000))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("job",nargs="?")
    cli.add_argument("arm",nargs="?")
    cli.add_argument("--worker",action="store_true")
    cli.add_argument("--smoke",action="store_true")
    cli.add_argument("--count",type=int,default=512)
    cli.add_argument("--workers",type=int,default=12)
    cli.add_argument("--build",default="native-q8-final")
    cli.add_argument("--deadline",type=datetime.fromisoformat,default=DISPATCH_END)
    args=cli.parse_args()
    if args.worker:
        worker()
    else:
        raise SystemExit(supervise(args))
