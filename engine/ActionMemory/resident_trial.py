"""Optimistic bound with a frozen 4K rollout already packed on-device, plus CUDA capture feasibility."""
import copy
import gc
import json
import sys
from survey import CLOCK,publish_fresh,trainer,with_minibatch,sample
from deploy import *
from collect import online_pool
from learning import Rollout,prior
def run(arm):
    cp=torch.load(ENGINEERING/arm/"latest.pt",weights_only=False,map_location="cpu")
    dst=WORK/"survey"/("resident-"+arm);dst.mkdir(exist_ok=True)
    db,h,o,ema,sd,w,mask,_=publish_fresh(cp,arm,dst,4)
    fixed=json.loads(gzip.decompress(online_pool.FIXED.read_bytes()))["roots"]
    try:t=CLOCK();batch,r=sample(cp,w,fixed,mask,4096);collect=CLOCK()-t
    finally:w.close()
    t=CLOCK();corpus=Rollout([r[1] for r in batch],"B2","cuda",True,False);torch.cuda.synchronize();pack=CLOCK()-t
    results=[]
    for cached in (False,True,True,False):
        _,heads,opt,_,sd=trainer.learner(arm,cp)
        alg=with_minibatch(768)
        times=[]
        class Timed:
            def select(self,ids):
                tick=CLOCK();data=corpus.select(ids)
                # Time submission only. Avoid changing synchronization inside the learner.
                times.append(CLOCK()-tick)
                return data
        if cached:alg.__globals__["Rollout"]=lambda *args:Timed()
        torch.set_rng_state(cp["cpu_rng"]);torch.cuda.set_rng_state(cp["cuda_rng"])
        t=CLOCK();report=alg(heads,opt,batch,sd,1.5);torch.cuda.synchronize();elapsed=CLOCK()-t
        results.append(dict(resident=cached,s=elapsed,parity=report["parity"],launch_select_s=sum(times),epochs=report["epochs"]))
        del heads,opt,sd
    result=dict(collect_s=collect,pack_s=pack,results=results)
    save(OUT/("resident-"+arm+".json"),result)
    if arm=="R3":
        ids=torch.arange(32);d=corpus.select(ids)
        group=torch.tensor([2 if r[9]=="C" else int(r[0][0]!=prior.COMBAT) for r in batch[:32]],device="cuda")
        try:
            with torch.no_grad():
                h.forward(d,group,1.5);torch.cuda.synchronize()
                with torch.cuda.graph(torch.cuda.CUDAGraph()):h.forward(d,group,1.5)
            result["capture"]="success"
        except Exception as e:result["capture"]=repr(e)[:1500]
        save(OUT/("resident-"+arm+".json"),result)
if __name__=="__main__":run(sys.argv[1])
