"""Two weight-independent preprocessing threads share only one policy generation."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter,defaultdict
import time
import numpy as np
from base import *
from roots import Draw
from deploy import run_jobs
from learning import prior,credit,update
from train_support import root_key
from rollout import Rollout,Corpus,typed,transfer,FORMS

def collect(w,groups,state,rng,mask,observed=False,draw_factory=Draw):
    started=time.perf_counter()
    draw=draw_factory(groups,state,rng)
    samples=[];pending=[];logs=[];futures=[];successes=defaultdict(list)
    prep_s=worker_s=0.
    with ThreadPoolExecutor(2) as pool:
        while len(samples)<4096:
            count=min(64,max(8,(4096-len(samples)+20)//21))
            jobs=[dict(**draw.get(),task="C",sample=True,rng=rng.getrandbits(63),prune=True,temperature=1.5,
                       local=True,upgrade=True,labels=not observed,observed=observed) for _ in range(count)]
            tick=time.perf_counter()
            rows,shards=run_jobs(w,jobs)
            worker_s+=time.perf_counter()-tick
            for j,r in zip(jobs,rows):
                k=root_key(j)
                successes[k].append(r["status"]=="BattleVictory")
                logs.append([j["id"],j["seed"],k,j["enc"],r["build_id"],r["status"],r["steps"],r["actions_hash"],r["forecast"]])
            for shard in shards:
                reader=prior.Reader(shard/"rollout.bin")
                for r in read(shard/"episodes.json"):
                    if not r["valid"]:continue
                    ep=[reader.frame(mask) for _ in range(r["steps"])]
                    credit(ep,r)
                    targets=r["observed"] if observed else r["labels"]
                    for row,y in zip(ep,targets,strict=True):
                        if observed:
                            status,values=y
                            if len(values)!=7 or status not in (0,1,2,3):raise ValueError("observed transition")
                            row.append((status,np.asarray(values,np.float32)))
                        else:
                            a=np.asarray(y,np.float32)
                            if a.shape!=(row[1].m,6):raise ValueError("candidate alignment")
                            row.append(a)
                        pending.append(row[1])
                    samples.extend(ep)
                    if len(pending)>=256:
                        futures.append((pending,pool.submit(typed,pending,FORMS,True)))
                        pending=[]
                if reader.pos!=len(reader.data):raise ValueError("native frames")
            if len(logs)>1024:raise ValueError("insufficient valid fights")
        batch=rng.sample(samples,4096)
        tick=time.perf_counter()
        if pending:futures.append((pending,pool.submit(typed,pending,FORMS,True)))
        views={}
        for records,work in futures:views.update(zip(map(id,records),work.result()))
        dataset=object.__new__(Rollout)
        dataset.device,dataset.pinned,dataset.meter="cuda",False,None
        dataset.cpu=Corpus([views[id(x[1])] for x in batch],"B2")
        dataset.columns=transfer(dataset.cpu.data,"cuda")
        torch.cuda.synchronize()
        prep_s=time.perf_counter()-tick
    for k,values in successes.items():state["success"][k]=.8*state["success"].get(k,.5)+.2*np.mean(values)
    return batch,dataset,dict(episodes=logs,worker_s=worker_s,prep_tail_s=prep_s,collect_s=time.perf_counter()-started,
                              executed=len(samples),effective=4096)

class Mechanisms:
    def __init__(self,batch,proof=False):
        self.targets=[x[12] for x in batch]
        self.sums=np.zeros((6,4))
        self.grad={}
        self.proof=proof
        self.steps=0
        self.scale=0.
    def __call__(self,heads,idx):
        y=torch.as_tensor(np.concatenate([self.targets[i] for i in idx.tolist()]),device="cuda")
        z=heads.pred
        if z.shape!=y.shape or not z.isfinite().all():raise ValueError("invalid mechanism outputs")
        valid=y!=-999
        y=y.masked_fill(~valid,0.)
        losses=F.smooth_l1_loss(z,y,reduction="none")
        binary=[3,5]
        losses[:,binary]=F.binary_cross_entropy_with_logits(z[:,binary],y[:,binary],reduction="none")
        totals=valid.sum(0)
        loss=((losses*valid).sum(0)/totals.clamp_min(1)).sum()/(totals>0).sum().clamp_min(1)
        scaled=.10*loss
        if self.proof and self.steps==0:
            params=dict(heads.net.named_parameters())
            names=["mechanism_aux.weight"]+(["memory.kv.weight","memory.query.weight"] if heads.arm!="R0" else ["actor.weight"])
            if heads.arm=="R3":names.append("memory.write.weight")
            grad=torch.autograd.grad(scaled,[params[k] for k in names],retain_graph=True)
            self.grad={k:float(g.norm()) for k,g in zip(names,grad)}
            if not all(0<v<float("inf") for v in self.grad.values()):raise ValueError(self.grad)
        with torch.no_grad():
            err=(z-y).abs()
            err[:,binary]=((z[:,binary]>0)!=(y[:,binary]>0)).float()
            self.sums+=torch.stack([totals,(err*valid).sum(0),(y*valid).sum(0),totals.new_full((6,),len(y))],1).cpu().numpy()
        self.steps+=1;self.scale+=float(scaled.detach())
        return scaled
    def report(self):return dict(sums=self.sums.tolist(),weighted_loss=self.scale/self.steps,gradient=self.grad)

def learn(heads,opt,batch,sd,corpus,proof):
    mechanisms=Mechanisms(batch,proof)
    result=update(heads,opt,batch,sd,1.5,corpus=corpus,candidate_loss=mechanisms)
    result["mechanisms"]=mechanisms.report()
    return result
