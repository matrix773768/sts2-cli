"""Measure separate first-act arm wall clocks on interleaved, fixed seed blocks."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256 as rank
import threading
from time import perf_counter

from review_paths import EXT,OUT,RAW,read,receipt,save,seal,sha,verify_asset
from classic import configure
from e_route import Adapter,routing
from pipeline import p
import pipeline

WORKERS=8
BLOCK=32
N=192


def run():
    base=read(EXT/"act1-route-plan.json")
    policy=read(EXT/"act1-route-policy.json")
    seeds=sorted(base["seeds"],key=lambda x:rank(f"CAPACITY-REVIEW timing {x}".encode()).digest())[:N]
    seal(OUT/"timing-plan.json",dict(seeds=seeds,source=sha(EXT/"act1-route-policy.json"),
         blocks=BLOCK,workers=WORKERS,order="alternate which arm runs first in each matched seed block"))
    routing.RAW=RAW/"timing"
    routing.RAW.mkdir(parents=True,exist_ok=True)
    pipeline.RAW=p.native.LOG=p.wire.LOG=routing.RAW
    routing.TEACHER_B=policy["challenger"]
    sessions=[]
    local=threading.local()
    ready=threading.Barrier(WORKERS)

    def init(_):
        local.session=Adapter(policy)
        sessions.append(local.session)
        ready.wait(timeout=90)

    def task(item):
        label,group=item
        rows=[]
        for seed in group:
            data=local.session.play(seed,label)
            assert data["native"]["invalid"]==0 and data["world"]["status"] in ("Boss1Clear","Death")
            rows.append(data)
        return rows

    clock=[]
    try:
        with ThreadPoolExecutor(WORKERS) as pool:
            begun=perf_counter()
            list(pool.map(init,range(WORKERS)))
            startup=perf_counter()-begun
            for i in range(0,N,BLOCK):
                batch=seeds[i:i+BLOCK]
                durations={}
                for arm in (("A","B-Hard") if i//BLOCK%2==0 else ("B-Hard","A")):
                    start=perf_counter()
                    rolls=[row for chunk in pool.map(task,[(arm,batch[j:j+4]) for j in range(0,BLOCK,4)]) for row in chunk]
                    elapsed=perf_counter()-start
                    begin_proof=perf_counter()
                    world=[x["world"] for x in rolls]
                    checked=list(pool.map(lambda b:p.tape_audit.verify(b,verify_asset(policy["full_proof"])),
                                           [world[j:j+4] for j in range(0,BLOCK,4)]))
                    proof=[a for b in checked for a in b]
                    verify_s=perf_counter()-begin_proof
                    assert [w["world"] for w in proof]==batch
                    file=routing.RAW/f"{i:03}-{arm}.json.gz"
                    save(file,dict(rows=rolls,proof=proof))
                    durations[arm]=dict(elapsed_s=elapsed,verify_s=verify_s,verified=len(proof),raw=receipt(file))
                clock.append(dict(offset=i,arms=durations))
                print("Matched timing batch",i//BLOCK+1,flush=True)
    finally:
        for session in sessions:
            session.close()
    sums={a:sum(r["arms"][a]["elapsed_s"] for r in clock) for a in ("A","B-Hard")}
    save(OUT/"deployment-timing.json",dict(seeds=N,batches=clock,setup_s=startup,
        elapsed_s=sums,relative=sums["B-Hard"]/sums["A"]-1,
        wall_scope="ordinary/unknown J-B; B40 only in Elite/Boss; single-arm batch wall with alternating order; proofs timed separately"))


if __name__=="__main__":
    configure()
    run()
