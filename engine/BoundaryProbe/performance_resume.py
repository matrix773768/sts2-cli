"""Resume the identical sealed worlds on all available processors after a user-requested host change."""
from paths import *
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
import ctypes as ct, multiprocessing, subprocess, threading
from ctypes import wintypes as wt
sys.path.insert(0,str(REPO/"tools"))
from training_manager import windows as win

def initialize():
    import panels
    global runner,scorer,local
    runner=panels;scorer=panels.value();local=threading.local()
def one(payload):
    stage,arm,seed=payload
    if not hasattr(local,"outside"):local.outside=runner.native.scorer()
    runner.run_block(stage,arm,seed,4,scorer,local.outside)
def two(items):
    with ThreadPoolExecutor(len(items)) as lanes:list(lanes.map(one,items))
def cpu():
    stats=win.JobAccounting();win.checked(win.query_job(None,1,ct.byref(stats),ct.sizeof(stats),None));return sum(stats.times[:2])/1e7
def run():
    conf=read(OUT/"formal-seal.json")
    assert sha(EXE)==conf["new_exe"] and all(sha(HERE/k)==v for k,v in conf["code"].items())
    start=conf["splits"]["run"][0];n=conf["run_worlds"]
    folder=LOG/"formal-run";arms=conf["run_arms"];resources=win.resources(REPO,gpu=False)
    processors=os.cpu_count() or 2
    workers=min((processors+1)//2,max(1,((resources["ram_mb"] or 8000)-2500)//850))
    before={a:len(list((folder/a).glob("*.gz")))*4 for a in arms}
    historical={a:read(folder/(a+"-clock.json")) for a in arms}
    receipt=dict(start=time.time(),workers=workers,lanes=2*workers,logical_processors=processors,ram_free_mb=resources["ram_mb"],before=before,quiet_clocks=historical,arms={},seal=sha(OUT/"formal-seal.json"),configuration="normal priority, inherited all available cores; CPU-only, one Torch intra-op thread, identical query/batch shape")
    write(OUT/"performance-switch.json",receipt)
    ctx=multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(workers,mp_context=ctx,initializer=initialize) as pool:
        for a in arms:
            missing=[("formal-run",a,start+i) for i in range(0,n,4) if not (folder/a/f"{start+i}.json.gz").exists()]
            begin=time.time();t=cpu()
            list(pool.map(two,[missing[i:i+2] for i in range(0,len(missing),2)]))
            elapsed=time.time()-begin;used=cpu()-t
            ids=[i for _,_,i in missing];assert all((folder/a/f"{start+i}.json.gz").exists() for i in range(0,n,4))
            old=historical[a].copy();old["wall_s"]+=elapsed;old["cpu_s"]+=used
            old["uncapped_phase"]=dict(start=begin,wall_s=elapsed,cpu_s=used,shards=ids)
            write(folder/(a+"-clock.json"),old)
            receipt["arms"][a]=dict(worlds=4*len(missing),wall_s=elapsed,cpu_s=used,shards=ids)
            write(OUT/"performance-switch.json",receipt)
        # Both replay and scoring parity on pre-switch physical worlds, independent of formal outcomes.
        for a in arms:
            list(pool.map(two,[[("placement-parity",a,start)]]))
            import gzip,orjson
            unpack=lambda p:orjson.loads(gzip.decompress(p.read_bytes()))["rows"]
            old=unpack(folder/a/f"{start}.json.gz");new=unpack(LOG/"placement-parity"/a/f"{start}.json.gz")
            for x,y in zip(old,new):
                for k in ("actions","settlements","hash","status","potions"):assert x[k]==y[k],(a,k)
                def semantic(r):return [{k:v for k,v in m.items() if k!="scoring_ns"} for m in r["menus"]]
                assert semantic(x)==semantic(y)
    receipt["placement_parity"]=dict(worlds_per_arm=4,physical_tapes=True,all_scores_choices_paths=True)
    receipt["end"]=time.time();write(OUT/"performance-switch.json",receipt)
    # Use the unchanged statistical analysis executable in a fresh import context.
    subprocess.run([sys.executable,"-X","utf8",str(HERE/"evaluate.py"),"summarize","run"],check=True)
def host():
    assert (LOG/"stop").exists()
    previous=read(OUT/"shutdown.json");assert previous["drained"] and previous["epoch"]>read(OUT/"formal-seal.json")["epoch"]
    write(OUT/"quiet-handoff.json",previous)
    start=time.time();rc=None
    with win.process_tree() as job,(LOG/"performance.log").open("ab",buffering=0) as f:
        env=dict(os.environ,OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",PYTHONUNBUFFERED="1",PYTHONUTF8="1")
        proc=subprocess.Popen([sys.executable,"-X","utf8",__file__,"worker"],env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|4)
        try:
            win.attach(job,proc.pid);assert ct.windll.ntdll.NtResumeProcess(wt.HANDLE(int(proc._handle)))==0
            rc=proc.wait(timeout=max(1,END-time.time()-180))
        finally:
            stats=win.JobAccounting();win.checked(win.query_job(job,1,ct.byref(stats),ct.sizeof(stats),None))
            win.drain(job);proc.wait()
    stop=dict(epoch=time.time(),deadline=END,drained=True,interrupted=[] if rc==0 else ["uncapped-confirmation"],quiet_handoff=previous)
    write(OUT/"shutdown.json",stop)
    write(LOG/"queue/performance-resume.done",dict(start=start,end=time.time(),exit=rc,cpu_s=sum(stats.times[:2])/1e7))
    if rc!=0:raise RuntimeError(("performance resume",rc))
if __name__=="__main__":
    if sys.argv[1]=="worker":run()
    else:host()

