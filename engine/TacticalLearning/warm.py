"""Bounded auxiliary-only warmup; model selection uses only development worlds."""
import argparse
import time
import numpy as np
from checkpoint import Session,directory,writer
from supervision import Bank,assess
from contract import OUT,SCALES,TASKS,assets
from policy import torch,base,publish

def score(metrics):
    vals=[]
    for mode,data in metrics.items():
        for k,name in enumerate(TASKS):
            a=data["tasks"].get(name,{})
            if k in (5,10) and a.get("n") and a["tp"]+a["fn"]>0:vals.append(1-2*a["tp"]/max(1,2*a["tp"]+a["fp"]+a["fn"]))
            elif a.get("n"):vals.append(a["mae"]/SCALES[k])
            if mode=="search" and a.get("lower",{}).get("multistep_n"):vals.append(a["lower"]["multistep_violation"]/SCALES[k])
    return float(np.mean(vals))

@torch.no_grad()
def migration(h,bank):
    h.net.eval();maxerr=0.;vmax=0.;diff=[];lp_diff=[];flips=0
    for k in range(0,len(bank.records),96):
        ids=list(range(k,min(k+96,len(bank.records))))
        h.legacy_score=True
        _,_,_,(lp,v,a,_,_)=bank.batch(ids,h)
        sizes=np.diff(bank.starts)[ids];chosen=sizes.cumsum()-sizes+np.array([bank.tags[i][0] for i in ids])
        native=np.asarray([bank.old[i] for i in ids])
        maxerr=max(maxerr,float(abs(lp[chosen].cpu().numpy()-native[:,0]).max()))
        vmax=max(vmax,float(abs(v[:,1].cpu().numpy()-native[:,1]).max()))
        h.legacy_score=False
        _,_,_,(l2,_,b,_,_)=bank.batch(ids,h)
        diff.extend((b-a).cpu().tolist());lp_diff.extend((l2-lp).cpu().tolist())
        for x,y in zip(a.split(sizes.tolist()),b.split(sizes.tolist())):flips+=int(x.argmax()!=y.argmax())
    if max(maxerr,vmax)>=4e-5:raise ValueError((maxerr,vmax))
    return dict(roots=len(bank.records),logp_max=maxerr,value_max=vmax,greedy_changes=flips,
                mean_abs_logit=float(np.mean(np.abs(diff))),max_abs_logit=float(max(np.abs(diff))),mean_abs_logp=float(np.mean(np.abs(lp_diff))))

def main(name,steps):
    folder=directory(name)
    with writer(folder):
        if (folder/"latest.pt").exists():raise FileExistsError(folder)
        s=Session(folder);mask=np.asarray([r[1] for r in s.db["rows"]])
        train={m:Bank("train",m,mask) for m in ("observed","search","practice")}
        dev={m:Bank("dev",m,mask) for m in train}
        h=s.h
        mig=migration(h,dev["search"]); report=dict(migration=mig,dev={})
        def probe():return {mode:assess(h,b,mode) for mode,b in dev.items()}
        metrics=probe();s.best=score(metrics);report["dev"]["0"]=dict(score=s.best,metrics=metrics)
        s.save(["start.pt","best.pt"])
        # Keep inherited policy parameters fixed during warmup; PPO later re-enables its REP-6B set.
        for k,p in h.net.named_parameters():p.requires_grad_(k.startswith(("direct_num.","tactical.")))
        tick=time.perf_counter();grad={}
        for step in range(1,steps+1):
            h.net.train();s.opt.zero_grad(set_to_none=True)
            loss=0.
            for m,weight in (("observed",.4),("search",.35),("practice",.25)):
                value,g=train[m].loss(h,s.aux_rng,64,step in (1,2));loss+=weight*value
                if g:grad.update({m+"/"+k:weight*v for k,v in g.items()})
            loss.backward();torch.nn.utils.clip_grad_norm_(h.net.parameters(),1.,error_if_nonfinite=True)
            s.opt.step();s.ema_step();s.warm+=1
            if step%150==0 or step==steps:
                metrics=probe();value=score(metrics);best=value<s.best
                if best:s.best=value
                publish(s.db,h,folder);s.save(["best.pt"] if best else [])
                report["dev"][str(step)]=dict(score=value,metrics=metrics,best=best)
                report.update(wall_s=time.perf_counter()-tick,gradients=grad,latest=s.index())
                base.save(OUT/"warmup.json",report);print(step,value,flush=True)
        base.save(OUT/"warm-best.json",dict(file=assets.entry(folder/"best.pt"),score=s.best))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("name");p.add_argument("--steps",type=int,default=600)
    a=p.parse_args();main(a.name,a.steps)
