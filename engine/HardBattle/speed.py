"""Measure real Hard production in the FAST-1 eight-process, 16-lane topology."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import multiprocessing as mp
import queue
import time
import traceback

from battle import compact_evaluator, result
from hard_paths import OUT, RAW, ROOMS, bind, clock, delta, pinned, read, save, sha


def process(arm, tasks, done):
    play, audit, close=compact_evaluator(arm)
    def run():
        while True:
            job=tasks.get()
            if job is None:
                return
            path,panel,batch=job
            try:
                t=time.perf_counter()
                queries=[row["job"] for row in batch]
                worlds,extra=play(queries)
                models=time.perf_counter()
                proofs=audit(queries,worlds)
                verified=time.perf_counter()
                rows=[result(*x) for x in zip(batch,worlds,proofs,extra,strict=True)]
                save(path,dict(panel=panel,records=rows,verified=True,arm=arm))
                done.put(("ok",(bind(path),len(rows),models-t,verified-models,time.perf_counter()-verified)))
            except BaseException:
                done.put(("bad",traceback.format_exc()))
                raise
    try:
        with ThreadPoolExecutor(2) as pool:
            futures=[pool.submit(run) for _ in range(2)]
            for f in futures:
                f.result()
    finally:
        close()


def evaluate(arm, entries, panel, rep, references):
    ctx=mp.get_context("spawn")
    tasks,done=ctx.Queue(),ctx.Queue()
    work=[ctx.Process(target=process,args=(arm,tasks,done)) for _ in range(8)]
    batch=[entries[i:i+8] for i in range(0,len(entries),8)]
    batches=[]
    started=clock()
    for p in work:
        p.start()
    try:
        for ix,state in enumerate(("cold","warm")):
            t=started if ix==0 else clock()
            directory=RAW/"production"/arm/f"{rep}-{state}"
            for i,b in enumerate(batch):
                tasks.put((directory/f"{i:04}.json.gz",panel,b))
            records=[]
            while len(records)<len(batch):
                try:
                    what,message=done.get(timeout=3)
                except queue.Empty:
                    if any(not p.is_alive() for p in work):
                        raise RuntimeError([p.exitcode for p in work])
                    continue
                if what=="bad":
                    raise RuntimeError(message)
                records.append(message)
            end=clock()
            for pin,*_ in records:
                for r in read(pinned(pin))["records"]:
                    ref=references[r["seed"],r["offset"]]
                    assert {k:v for k,v in r.items() if k not in ("clock","cost")}=={
                        k:v for k,v in ref.items() if k not in ("clock","cost")}
            batches.append(dict(state=state,files=[r[0] for r in records],rows=sum(r[1] for r in records),
                                play_worker_s=sum(r[2] for r in records),audit_worker_s=sum(r[3] for r in records),
                                write_worker_s=sum(r[4] for r in records),**delta(t,end)))
        for _ in range(16):
            tasks.put(None)
        for p in work:
            p.join()
        assert all(p.exitcode==0 for p in work)
    finally:
        for p in work:
            if p.is_alive():
                p.terminate()
                p.join()
        tasks.close()
        done.close()
    return batches


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--arm",nargs="+",choices=("A32","O64","O96"),default=["A32","O64","O96"])
    parser.add_argument("--per-room",type=int,default=128)
    parser.add_argument("--single-order",action="store_true")
    args=parser.parse_args()
    panel=OUT/"panel.json"
    rows=read(panel)["panels"]
    receipt=sha(panel)
    entries=[r for pair in zip(*(rows[k][:args.per_room] for k in ROOMS),strict=True) for r in pair]
    for rep in range(1 if args.single_order else 2):
        for arm in (args.arm if rep==0 else reversed(args.arm)):
            dest=OUT/f"production-{arm}-{args.per_room}-{rep}.json"
            if dest.exists():
                assert read(dest)["panel"]==receipt
                continue
            references={}
            for pin in read(OUT/f"battle-{arm}.json")["files"]:
                for r in read(pinned(pin))["records"]:
                    references[r["seed"],r["offset"]]=r
            result=evaluate(arm,entries,receipt,rep,references)
            save(dest,dict(arm=arm,panel=receipt,per_room=args.per_room,lanes=16,processes=8,batches=result))
            print(arm,rep,[(r["state"],r["rows"],round(r["wall"],2)) for r in result],flush=True)

if __name__=="__main__":
    main()
