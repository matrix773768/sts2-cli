"""Measure native and encoder throughput in the same time interval as training."""
import subprocess,json
from backends import compare,measure
from bench import *
from profile_run import pinned
def active(pool,panel,path,mode,kernel,label,native_lanes,native_threads,enc_lanes):
    folder=LOG/("load-"+label+"-"+str(time.time_ns()));folder.mkdir()
    jobs=[]
    try:
        for kind,lanes,threads in [("native",native_lanes,native_threads),("encode",enc_lanes,1)]:
            for i in range(lanes):
                with (folder/f"{kind}-{i}.log").open("ab") as log:
                    jobs.append(subprocess.Popen([sys.executable,HERE/"load_worker.py",folder,kind,str(i),str(lanes),str(threads)],
                        stdout=log,stderr=subprocess.STDOUT))
        until=time.time()+80
        while len(list(folder.glob("*/*.ready")))<len(jobs):
            if any(p.poll() is not None for p in jobs) or time.time()>until:raise RuntimeError(f"worker startup failed: {folder}")
            time.sleep(.2)
        (folder/"start").touch();time.sleep(4)
        begin=time.time();windows=[]
        for i in range(2):windows.append(measure(pool,panel,path,mode,kernel,f"{label}-{i}"))
        end=time.time()
    finally:
        (folder/"stop").touch()
        for p in jobs:p.wait(timeout=70)
    assert all(p.returncode==0 for p in jobs)
    rates={}
    for kind in ["native","encode"]:
        data=[json.loads(s) for p in (folder/kind).glob("*.jsonl") for s in p.read_text().splitlines()]
        finished=sum(begin<b<=end for _,a,b in data)*16
        rates[kind]=dict(completed_worlds=finished,worlds_per_s=finished/(end-begin),
            total_replayed_worlds=len(data)*16)
    return dict(windows=windows,rates=rates,elapsed_s=end-begin,native_workers=native_lanes*native_threads,
                encoders=enc_lanes,folder=folder.name)
def run(pool,panel,path):
    # Time even candidates that failed trajectory tolerances, for diagnosis only.
    ablations=[]
    for mode in ["deferred","transfer","prefetch"]:
        ablations.append(run_block(pool,panel,path,mode,"cost-only-"+mode));emit("input-cost",ablations)
    mode,kernel=compare(pool,panel,path)
    results={}
    for label,n,t,e in [("original_allocation",4,3,4),("reduced_allocation",2,2,2)]:
        if time.time()>DEADLINE-145:break
        results[label]=active(pool,panel,path,mode,kernel,label,n,t,e);emit("competition",results)
    if time.time()<DEADLINE-140:
        emit("cpu",run_block(pool,panel,path,"baseline","cpu-reference",device="cpu"))
    emit("frozen-after",pinned())
