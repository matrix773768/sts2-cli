"""Time each canonical PPO component on an isolated copy of saved on-policy frames."""
from unittest.mock import patch
from survey import trainer
from deploy import *
from learning import prior,credit,update
import numpy as np
def run():
    results={}
    for arm in ("R0","R1","R2","R3"):
        cp=torch.load(ENGINEERING/arm/"latest.pt",weights_only=False,map_location="cpu")
        db,h,opt,ema,sd=trainer.learner(arm,cp)
        mask=np.asarray([r[1] for r in db["rows"]])
        rows=[]
        for folder in sorted((WORK/"accept"/(arm+"-latest")).glob("worker-*")):
            reader=prior.Reader(folder/"rollout.bin")
            for r in read(folder/"episodes.json"):
                if not r.get("valid"):continue
                episode=[reader.frame(mask) for _ in range(r["steps"])]
                credit(episode,r);rows+=episode
        rows=rows[:min(384,len(rows))]
        spans={"forward":[],"backward":[],"adam":[]}
        def time_fn(key,func):
            def call(*args,**kwargs):
                a=torch.cuda.Event(enable_timing=True);b=torch.cuda.Event(enable_timing=True)
                a.record();res=func(*args,**kwargs);b.record();spans[key].append((a,b));return res
            return call
        torch.cuda.reset_peak_memory_stats()
        with patch.object(h,"forward",time_fn("forward",h.forward)),patch.object(torch.Tensor,"backward",
             time_fn("backward",torch.Tensor.backward)),patch.object(opt,"step",time_fn("adam",opt.step)):
            result=update(h,opt,rows,sd,1.5)
        torch.cuda.synchronize()
        results[arm]=dict(n=len(rows),epochs=result["epochs"],peak_bytes=result["peak_gpu_bytes"],parity=result["parity"],
            event_ms={key:[a.elapsed_time(b) for a,b in pairs] for key,pairs in spans.items()})
    save(OUT/"four-arm-device.json",results)
if __name__=="__main__":run()
