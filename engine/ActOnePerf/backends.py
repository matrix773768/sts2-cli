"""Optional performance-only implementations. Official training modules stay untouched."""
from contextlib import contextmanager
from unittest.mock import patch
import bench,variants
from bench import *
from fast_dag import UnboundDAG
@contextmanager
def backend(name):
    base_reset=bench.reset
    def initialize(path,device="cuda"):
        model,opt,rng,old=base_reset(path,device)
        if name in ("dag","dag-fused"):model.__class__=UnboundDAG
        if name in ("fused","dag-fused"):
            for group in opt.param_groups:
                group["fused"]=True;group["foreach"]=False
            for v in opt.state.values():v["step"]=v["step"].to(device)
        return model,opt,rng,old
    with patch.object(bench,"reset",initialize),patch.object(variants,"reset",initialize):
        yield
def measure(pool,panel,path,input_mode,kernel,tag):
    with backend(kernel):r=run_block(pool,panel,path,input_mode,tag)
    r["backend"]=kernel
    return r
def compare(pool,panel,path):
    input_mode=read(OUT/"choice.json")["mode"]
    reference=variants.probe(pool,path,"baseline");equiv={}
    candidates=["dag","fused","dag-fused"]
    for name in candidates:
        with backend(name):
            trial=variants.probe(pool,path,input_mode)
            equiv[name]=variants.equivalent(reference,trial)
            equiv[name]["resume"]=variants.equivalent(trial,variants.probe(pool,path,input_mode,True))
    emit("backend-equivalence",equiv)
    valid=[name for name in candidates if equiv[name]["accepted"] and equiv[name]["resume"]["accepted"]]
    rows=[]
    for i,k in enumerate(["original",*candidates,*reversed(candidates),"original"]):
        if time.time()>DEADLINE-325:break
        rows.append(measure(pool,panel,path,input_mode,k,f"backend-{i}"));emit("backends",rows)
    allowed={r["backend"] for r in rows} & {"original",*valid}
    med={k:float(np.median([r["total_s"] for r in rows if r["backend"]==k])) for k in allowed}
    best=min(med,key=med.get) if allowed else "original"
    emit("final-choice",dict(input=input_mode,backend=best,median_seconds=med))
    return input_mode,best
