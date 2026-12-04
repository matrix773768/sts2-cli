"""Fixed worlds per trial. Fresh pools, warmed scorer per lane, independently replay every run."""
from host import HERE, REPO, OUT, job_cpu
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import os, sys, json, threading, time, hashlib, multiprocessing, gzip
START = 4290300000
N = 32

def init(mask, barrier):
    global p, scorer, local
    if mask:
        import ctypes
        assert ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(-1), ctypes.c_size_t(mask))
    sys.path.insert(0,str(HERE.parent/"BoundaryProbe"))
    import panels as p
    os.environ.pop("REP12B_QUIET",None)
    scorer = p.value()
    local = threading.local()
    barrier.wait(timeout=120)

def one(seed):
    begin = time.perf_counter()
    if not hasattr(local,"outside"): local.outside = p.native.scorer()
    judge = p.Judge(scorer,0)
    req=p.full(seed,infer=True,extended=True,search=True,open=True,probe=False,transition_limit=32)
    world,=p.sim([req],p.BASE_EXE,local.outside,judge)
    comp=p.native.compact(world)
    proof,=p.tape_audit.verify([comp],p.AUDIT)
    prior=p.read(p.LOG/"formal-run/A"/f"{seed-seed%4}.json.gz")["rows"][seed%4]
    _,menus,_=p.menu_records(world,judge,0,True)
    clean=lambda ms:[{k:v for k,v in m.items() if k!="scoring_ns"} for m in ms]
    assert comp["tape"]==prior["actions"] and proof["hash"]==prior["hash"] and clean(menus)==clean(prior["menus"])
    return dict(seed=seed,seconds=time.perf_counter()-begin,hash=proof["hash"],menus=len(menus))

def batch(seeds):
    with ThreadPoolExecutor(len(seeds)) as threads: return list(threads.map(one,seeds))

def run():
    orders=[[4,1,12,2,16,8],[8,16,2,12,1,4]]
    for rep,order in enumerate(orders):
        for lanes,mask in [(k,0) for k in order]+([(4,85),(4,3840)] if rep==0 else [(4,3840),(4,85)]):
            path=OUT/f"scale-{rep}-{lanes}-{mask}.json"
            if path.exists():continue
            processes=min(lanes,8) if lanes!=12 else 6
            threads=lanes//processes
            ctx=multiprocessing.get_context("spawn")
            gate=ctx.Barrier(processes)
            begin=time.time()
            cpu=job_cpu()
            with ProcessPoolExecutor(processes,mp_context=ctx,initializer=init,initargs=(mask,gate)) as pool:
                warm=list(pool.map(batch,[[START+i*threads+j for j in range(threads)] for i in range(processes)]))
                ready=time.time()
                at=job_cpu()
                rows=[r for group in pool.map(batch,[list(range(START+i,START+i+threads)) for i in range(0,N,threads)]) for r in group]
                stop=time.time()
                used=job_cpu()-at
            assert len({r["seed"] for r in rows})==N
            path.write_text(json.dumps(dict(lanes=lanes,mask=mask,rep=rep,processes=processes,threads=threads,start=begin,ready=ready,end=stop,cold_including_warm_worlds=ready-begin,cold_cpu=at-cpu,wall=stop-ready,cpu=used,rows=rows)))
            print(path.name,round(stop-ready,2),flush=True)
if __name__=="__main__":run()
