"""Overlap weight-free input preparation with later waves of the same frozen rollout."""
from concurrent.futures import ThreadPoolExecutor
from types import FunctionType
import gc
import hashlib
import json
import random
import copy
import time
from packing_trial import Partitioned
from survey import trainer,publish_fresh,with_minibatch,CLOCK
from deploy import *
from collect import collect,online_pool
from rollout import Rollout,Corpus,typed,transfer,FORMS
import numpy as np

def run(arm,workers,threads,size=4096,minibatch=768):
    cp=torch.load(ENGINEERING/arm/"latest.pt",map_location="cpu",weights_only=False)
    directory=WORK/"survey"/f"within-{arm}-{workers}-{threads}-{size}";directory.mkdir(exist_ok=True)
    db,heads,opt,ema,sd,w,mask,_=publish_fresh(cp,arm,directory,workers)
    fixed=json.loads(gzip.decompress(online_pool.FIXED.read_bytes()))["roots"]
    rng=random.Random();rng.setstate(cp["rng"])
    state=copy.deepcopy(cp["state"])
    originally=collect.__globals__["credit"]
    queued=[];futures=[];check=[];timings={}
    total_rows=0
    def submit():
        nonlocal queued
        if queued:
            chunk=queued;queued=[]
            futures.append((chunk,pool.submit(typed,chunk,FORMS,True)))
    def observe(ep,meta):
        nonlocal total_rows
        spans=originally(ep,meta)
        queued.extend(r[1] for r in ep);total_rows+=len(ep)
        if len(queued)>=256:submit()
        return spans
    def record(corpus):
        # Retain a reference for verification AFTER the timed update.
        check.append(corpus.cpu)
        return corpus
    def pretyped(records,mode,device,resident,pinned):
        tick=CLOCK()
        views=[prepared[id(r)] for r in records]
        c=object.__new__(Rollout);c.device,c.pinned,c.meter=device,pinned,None
        c.cpu=Corpus(views,mode);c.columns=transfer(c.cpu.data,device,pinned);torch.cuda.synchronize()
        timings["collate_h2d_s"]=CLOCK()-tick
        return record(c)
    try:
        with ThreadPoolExecutor(max(1,threads)) as pool:
            start=CLOCK()
            fn=FunctionType(collect.__code__,collect.__globals__|{"credit":observe if threads else originally})
            data,rec=fn(w,state,fixed,rng,mask,size)
            timings["collect_s"]=CLOCK()-start
            split=CLOCK();prepared={}
            if threads:
                submit()
                for chunk,f in futures:
                    prepared.update(zip(map(id,chunk),f.result()))
            timings["wait_s"]=CLOCK()-split
        alg=with_minibatch(minibatch)
        alg.__globals__["Rollout"]=pretyped if threads else lambda *args:record(Rollout(*args))
        torch.set_rng_state(cp["cpu_rng"]);torch.cuda.set_rng_state(cp["cuda_rng"])
        split=CLOCK();r=alg(heads,opt,data,sd,1.5);torch.cuda.synchronize()
        timings["learn_s"]=CLOCK()-split
        split=CLOCK()
        with torch.no_grad():
            for k,p in heads.net.named_parameters():ema[k].lerp_(p,.02)
        export(heads.net,db,directory,arm);w.publish()
        state["step"]+=1
        torch.save(dict(model=heads.net.state_dict(),ema=ema,optimizer=opt.state_dict(),rep6=cp["rep6"],
            state=state,rng=rng.getstate(),sd=sd,cpu_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state()),directory/"disposable.pt")
        timings["publish_save_s"]=CLOCK()-split
        wall=CLOCK()-start
        # Verify every numeric, categorical and physical binding column for this update.
        h=hashlib.sha256()
        for key,val in sorted(check[0].data.items()):
            h.update(key.encode())
            if torch.is_tensor(val):h.update(val.numpy().tobytes())
            else:h.update(repr(val).encode())
        trace=hashlib.sha256(json.dumps([(e["actions_hash"],e["status"],e["steps"]) for e in rec["episodes"]]).encode()).hexdigest()
        old=torch.tensor([[x[i] for i in (4,5,6,7,8)] for x in data],dtype=torch.float64).numpy().tobytes()
        return dict(arm=arm,workers=workers,prep_threads=threads,n=size,mb=minibatch,wall=wall,rate=size/wall,timing=timings,
            parity=r["parity"],epochs=r["epochs"],native_trajectories=trace,corpus=h.hexdigest(),targets=hashlib.sha256(old).hexdigest(),
            metrics=r["metrics"],prepared=total_rows,roots_s=rec["root_seconds"])
    finally:w.close()
def main():
    import sys
    arm=sys.argv[1];items=[]
    for workers,threads in [(4,0),(4,2),(8,2),(8,0),(4,0),(8,2)]:
        row=run(arm,workers,threads)
        if items:
            assert all(row[k]==items[0][k] for k in ("corpus","targets","native_trajectories","epochs"))
        items.append(row);save(OUT/("pipeline-"+arm+".json"),items);gc.collect()
if __name__=="__main__":main()
