"""Steady-state recheck. Fixed 48 worlds, persistent scorer threads, canonical candidate and tape checks."""
from host import HERE,REPO,OUT,job_cpu,win
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
import multiprocessing,threading,os,time,json,sys,hashlib,ctypes as ct,itertools
N=48
START=4290300000
def digest(p,ms):
    return hashlib.sha256(p.orjson.dumps([{k:v for k,v in m.items() if k!="scoring_ns"} for m in ms],option=p.orjson.OPT_SORT_KEYS)).hexdigest()
def init(mask,threads,gate):
    global p,scorer,local,executor,reference,lanes_per_worker
    if mask:
        assert ct.windll.kernel32.SetProcessAffinityMask(ct.c_void_p(-1),ct.c_size_t(mask))
    sys.path.insert(0,str(HERE.parent/"BoundaryProbe"))
    import panels as p
    os.environ.pop("REP12B_QUIET",None)
    scorer=p.value();local=threading.local();reference={}
    for seed in range(START,START+N,4):
        for r in p.read(p.LOG/"formal-run/A"/f"{seed}.json.gz")["rows"]:
            reference[r["world"]]=(r["actions"],r["hash"],digest(p,r["menus"]))
    lanes_per_worker=threads
    executor=ThreadPoolExecutor(threads)
    inner=threading.Barrier(threads)
    def setup(i):
        local.outer=p.native.scorer()
        inner.wait()
        return world(START+i)
    list(executor.map(setup,range(threads)))
    gate.wait(timeout=180)
def world(seed):
    tick=time.perf_counter()
    judge=p.Judge(scorer,0.)
    req=p.full(seed,infer=True,extended=True,open=True,search=True,transition_limit=32)
    w,=p.sim([req],p.BASE_EXE,local.outer,judge)
    comp=p.native.compact(w);proof,=p.tape_audit.verify([comp],p.AUDIT)
    count,ms,_=p.menu_records(w,judge,0,True)
    assert (comp["tape"],proof["hash"],digest(p,ms))==reference[seed]
    return [seed,time.perf_counter()-tick,len(comp["tape"]),proof["hash"]]
def block(seeds):return list(executor.map(world,seeds))
def ready(i):return os.getpid()
def run():
    orders=[[4,12,1,8,2,16,"P","E"],["E","P",16,2,8,1,12,4]]
    for rep,order in enumerate(orders):
        for tag in order:
            path=OUT/f"steady-{rep}-{tag}.json"
            if path.exists():continue
            lanes=tag if isinstance(tag,int) else 4;mask={"P":85,"E":3840}.get(tag,0)
            processes=lanes if lanes<=8 else lanes//2;threads=lanes//processes
            ctx=multiprocessing.get_context("spawn");gate=ctx.Barrier(processes)
            before=time.time();cpu0=job_cpu()
            with ProcessPoolExecutor(processes,mp_context=ctx,initializer=init,initargs=(mask,threads,gate)) as pool:
                list(pool.map(ready,range(processes)))
                hot=time.time();cpu1=job_cpu();rounds=[]
                for r in range(4 if lanes==8 and rep==1 else 1):
                    a=time.time();u=job_cpu()
                    rows=list(itertools.chain.from_iterable(pool.map(block,[list(range(i,i+threads)) for i in range(START,START+N,threads)])))
                    rounds.append(dict(wall=time.time()-a,cpu=job_cpu()-u,start=a,rows=rows))
                limits=win.ExtendedLimits();win.checked(win.query_job(None,9,ct.byref(limits),ct.sizeof(limits),None))
            path.write_text(json.dumps(dict(lanes=lanes,tag=tag,rep=rep,workers=processes,threads=threads,mask=mask,start=before,ready=hot,cold_s=hot-before,cold_cpu=cpu1-cpu0,rounds=rounds,job_peak_mb=limits.memory[3]/2**20)))
            print(tag,rep,rounds[0]["wall"],flush=True)
if __name__=="__main__":run()
