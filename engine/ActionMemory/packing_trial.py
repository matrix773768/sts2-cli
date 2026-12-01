"""Isolated packing and learner timing. Each variant starts at the same frozen snapshot."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gc
import hashlib
import inspect
import json
import statistics
import time
import numpy as np
import survey
from survey import CLOCK,trainer,with_minibatch,sample,publish_fresh
from deploy import *
from collect import online_pool
from rollout import Rollout, Corpus,typed,transfer,FORMS
from learning import update

class Partitioned(Rollout):
    def __init__(self,recs,mode,device,resident,pinned,threads):
        tick=CLOCK()
        chunks=[recs[i:i+256] for i in range(0,len(recs),256)]
        with ThreadPoolExecutor(threads) as executor:
            parts=executor.map(lambda chunk:typed(chunk,FORMS,mode!="A2"),chunks)
            views=[v for part in parts for v in part]
        split=CLOCK();self.cpu=Corpus(views,mode);packed=CLOCK()
        self.device,self.pinned,self.meter=device,pinned,None
        self.columns=transfer(self.cpu.data,device,pinned)
        torch.cuda.synchronize()
        self.timing=dict(typed=split-tick,collate=packed-split,h2d=CLOCK()-packed)
def same(a,b):
    assert a.keys()==b.keys()
    for k in a:
        if torch.is_tensor(a[k]):assert torch.equal(a[k],b[k]),k
        else:assert a[k]==b[k],k
def ab(arm):
    cp=torch.load(ENGINEERING/arm/"latest.pt",map_location="cpu",weights_only=False)
    dst=WORK/"survey"/("partition-"+arm);dst.mkdir(exist_ok=True)
    db,heads,opt,ema,sd,w,mask,_=publish_fresh(cp,arm,dst,4)
    fixed=json.loads(gzip.decompress(online_pool.FIXED.read_bytes()))["roots"]
    try:
        tick=CLOCK();batch,_=sample(cp,w,fixed,mask,4096);collection=CLOCK()-tick
    finally:w.close()
    records=[r[1] for r in batch]
    t=CLOCK();reference=Rollout(records,"B2","cuda",True,False);torch.cuda.synchronize();baseline=CLOCK()-t
    times=[]
    for workers in (1,2,4,8):
        t=CLOCK();variant=Partitioned(records,"B2","cuda",True,False,workers);elapsed=CLOCK()-t
        same(reference.cpu.data,variant.cpu.data)
        ix=torch.randperm(len(records))[:225];same(reference.select(ix),variant.select(ix))
        times.append(dict(workers=workers,wall=elapsed,component=variant.timing))
        del variant
    del reference
    best=min(times,key=lambda v:v["wall"])["workers"]
    results=[]
    for variant in ("original","partitioned","partitioned","original"):
        _,h,o,_,s=trainer.learner(arm,cp)
        u=with_minibatch(768)
        # Use an independent globals dictionary, with exactly one substituted corpus constructor.
        if variant=="partitioned":
            u.__globals__["Rollout"]=lambda *args:Partitioned(*args,best)
        torch.set_rng_state(cp["cpu_rng"]);torch.cuda.set_rng_state(cp["cuda_rng"])
        t=CLOCK();r=u(h,o,batch,s,1.5);torch.cuda.synchronize();elapsed=CLOCK()-t
        results.append(dict(variant=variant,wall=elapsed,epochs=r["epochs"],parity=r["parity"],metrics=r["metrics"]))
        del h,o,s
    return dict(arm=arm,collected_s=collection,original_pack_s=baseline,trials=times,learner=results)
def compile_test():
    from learning import Rollout
    from accept import fixture_jobs
    from learning import prior
    cp=torch.load(ENGINEERING/"R3/latest.pt",map_location="cpu",weights_only=False)
    d=WORK/"survey/compile";d.mkdir(exist_ok=True)
    db,h,o,ema,sd,w,mask,_=publish_fresh(cp,"R3",d,1)
    try:
        _,shards=run_jobs(w,fixture_jobs()[:1])
        frames=prior.Reader(shards[0]/"rollout.bin")
        rows=[frames.frame(mask) for _ in range(read(shards[0]/"episodes.json")[0]["steps"])]
    finally:w.close()
    data=Rollout([r[1] for r in rows],"B2","cuda",True,False).select(torch.arange(len(rows)))
    group=torch.full((len(rows),),2,device="cuda")
    def forward():return h.forward(data,group,1.5)[0]
    answer={}
    for method in ("compile","graph"):
        try:
            tick=CLOCK()
            if method=="compile":
                fun=torch.compile(forward,backend="inductor",fullgraph=True,dynamic=True)
                with torch.no_grad():fun()
            else:
                with torch.no_grad():
                    forward();torch.cuda.synchronize()
                    with torch.cuda.graph(torch.cuda.CUDAGraph()):forward()
            answer[method]=dict(seconds=CLOCK()-tick,success=True)
        except Exception as e:
            answer[method]=dict(seconds=CLOCK()-tick,success=False,reason=str(e)[:1600])
    save(OUT/"compilation.json",answer)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("arm",choices=("R0","R3","compile"));a=p.parse_args()
    if a.arm=="compile":compile_test()
    else:save(OUT/("partition-"+a.arm+".json"),ab(a.arm))
