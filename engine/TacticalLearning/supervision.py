"""Separate masked losses for sampled outcomes and bounded search evidence."""
import gzip
import json
import numpy as np
from contract import OUT,SCALES,TASKS,assets
from policy import Rollout,torch,F,prior,base
from pack import EVIDENCE
BINARY=(5,10)
DYNAMIC=("BodySlam","PerfectedStrike","Stack")

class Bank:
    def __init__(self,split,mode,mask):
        item=base.read(OUT/("practice.json" if mode=="practice" else "packed.json"))["files"][split+"-"+mode]
        reader=prior.Reader(assets.verify(item["packed"]))
        route={}
        if mode=="search":
            with gzip.open(assets.verify(base.read(OUT/"witness.json")),"rt") as f:
                route=dict(json.loads(line) for line in f)
        self.records=[];ys=[];es=[];depth=[];self.tags=[];self.origin=[];self.old=[]
        self.positive=[];self.special=[];self.eligible=[]
        with gzip.open(assets.verify(item["labels"]),"rt") as f:
            for line in f:
                rid,n,status,chosen,tag,online,pairs=json.loads(line)
                row=reader.frame(mask);record=row[1];i=len(self.records)
                assert row[4]==chosen and record.act[chosen,2]==tag[-1]
                y=np.zeros((record.m,14),np.float32);e=np.zeros_like(y,dtype=np.uint8)
                distance=np.zeros((record.m,14),np.uint8)
                if mode!="search":
                    values=np.asarray(online);good=values!=-999
                    y[chosen,:7]=np.where(good,values,0);e[chosen,:7]=good
                    if tag[0] in DYNAMIC:self.special.append(i)
                else:
                    for j,labels in enumerate(pairs):
                        physical=record.act[j,2];choice,combo,lengths=route[rid][physical]
                        distance[j,7:]=lengths
                        for k,v in enumerate(labels,7):
                            if v is not None:
                                y[j,k]=v[1]/SCALES[k]; e[j,k]=EVIDENCE[v[0]]
                    if any(route[rid][j][1] for j in record.act[:,2]):self.special.append(i)
                if ((y[:,BINARY]>0)&(e[:,BINARY]>0)).any():self.positive.append(i)
                if e.any():self.eligible.append(i)
                self.records.append(record);self.tags.append((chosen,tag,status));self.origin.append((rid,n))
                self.old.append((row[5],row[6]))
                ys.append(y);es.append(e);depth.append(distance)
        assert reader.pos==len(reader.data)
        self.corpus=Rollout(self.records,"B2","cuda",True,False)
        self.starts=np.cumsum([0]+[r.m for r in self.records])
        self.y=torch.as_tensor(np.concatenate(ys),device="cuda");self.e=torch.as_tensor(np.concatenate(es),device="cuda")
        self.depth=np.concatenate(depth)
    def draw(self,rng,size):
        pos=self.positive or self.eligible;sp=self.special or self.eligible
        ix=rng.choices(self.eligible,k=size//2)+rng.choices(pos,k=size//4)+rng.choices(sp,k=size-size//2-size//4)
        rng.shuffle(ix);return ix
    def batch(self,ix,h):
        idx=torch.as_tensor(ix,dtype=torch.long)
        d=self.corpus.select(idx)
        g=torch.full((len(ix),),2,device="cuda",dtype=torch.long)
        logits,lp,v,_=h.forward(d,g,1.5)
        loc=np.concatenate([np.arange(self.starts[i],self.starts[i+1]) for i in ix])
        return h.pred,self.y[loc],self.e[loc],(lp,v,logits,h.contribution.flatten(),loc)
    def loss(self,h,rng,size,proof=False):
        z,y,e,_=self.batch(self.draw(rng,size),h)
        return objective(z,y,e,h if proof else None)

def per_entry(z,y,e):
    d=z-y
    # Lower maximum bounds penalize only underestimates; upper minimum bounds only overestimates.
    d=torch.where(e==2,d.clamp_max(0),torch.where(e==3,d.clamp_min(0),d))
    loss=F.smooth_l1_loss(d,torch.zeros_like(d),reduction="none")
    loss[:,BINARY]=F.binary_cross_entropy_with_logits(z[:,BINARY],y[:,BINARY],reduction="none")
    return loss

def objective(z,y,e,h=None):
    valid=e!=0
    count=valid.sum(0)
    losses=(per_entry(z,y,e)*valid).sum(0)/count.clamp_min(1)
    weights=(count>0).float();weights=weights/weights.sum().clamp_min(1)
    gradients={}
    if h:
        for k in torch.nonzero(count).flatten().tolist():
            grad=torch.autograd.grad(losses[k]*weights[k],h.net.tactical.weight,retain_graph=True)[0]
            gradients[TASKS[k]]=float(grad.norm().detach())
    return (weights*losses).sum(),gradients

class JoinedLoss:
    def __init__(self,batch,search,rng,proof):
        self.targets=[row[12][1] for row in batch];self.chosen=[row[4] for row in batch]
        self.menu=[row[1].m for row in batch];self.search=search;self.rng=rng;self.proof=proof;self.grads={}
    def __call__(self,h,idx):
        ids=idx.tolist()
        sizes=np.asarray([self.menu[i] for i in ids]);positions=sizes.cumsum()-sizes+np.asarray([self.chosen[i] for i in ids])
        z=h.pred[positions];raw=torch.as_tensor(np.stack([self.targets[i] for i in ids]),device="cuda")
        e=torch.zeros_like(z,dtype=torch.uint8);y=torch.zeros_like(z)
        e[:,:7]=(raw!=-999);y[:,:7]=torch.where(raw!=-999,raw,0.)
        need=self.proof and not self.grads
        online,grad=objective(z,y,e,h if need else None)
        auxiliary,search_grad=self.search.loss(h,self.rng,64,need)
        self.grads.update(grad|search_grad)
        return .10*online+.12*auxiliary

@torch.no_grad()
def assess(h,bank,mode):
    h.net.eval();zs=[];ys=[];es=[];scores=[];old=[];current=[];flips=0;centered=[]
    for k in range(0,len(bank.records),128):
        ix=list(range(k,min(k+128,len(bank.records))))
        z,y,e,(lp,v,logits,read,loc)=bank.batch(ix,h)
        zs.append(z.cpu().numpy());ys.append(y.cpu().numpy());es.append(e.cpu().numpy());scores.extend(read.cpu().tolist())
        sizes=np.diff(bank.starts)[ix]
        for a,b in zip(logits.split(sizes.tolist()),read.split(sizes.tolist())):
            av=a.cpu().numpy();bv=b.cpu().numpy()
            flips+=int(av.argmax()!=(av-bv).argmax());centered.extend(abs(bv-bv.mean()).tolist())
        pick=sizes.cumsum()-sizes+np.array([bank.tags[i][0] for i in ix])
        current.extend(lp[pick].cpu().tolist());old.extend(bank.old[i][0] for i in ix)
    z,y,e=map(np.concatenate,(zs,ys,es));metrics={}
    def calc(k,mask):
        pred=z[mask,k];truth=y[mask,k]
        if len(pred)==0:return dict(n=0)
        if k in BINARY:
            pos=truth>0;guess=pred>0
            tp=int((pos&guess).sum());fp=int((~pos&guess).sum());fn=int((pos&~guess).sum());tn=int((~pos&~guess).sum())
            return dict(n=len(pos),tp=tp,fp=fp,fn=fn,tn=tn,recall=tp/max(1,tp+fn),precision=tp/max(1,tp+fp),fpr=fp/max(1,fp+tn))
        delta=(pred-truth)*SCALES[k]
        return dict(n=len(pred),mae=float(abs(delta).mean()),bias=float(delta.mean()))
    for k,name in enumerate(TASKS):
        if not (e[:,k]>0).any():continue
        exact=np.isin(e[:,k],[1,4,5])
        data=calc(k,exact)
        if mode=="search":
            data["multistep_witness_exact"]=calc(k,exact&(bank.depth[:,k]>=2))
            for label,code in [("lower",2),("upper",3)]:
                m=e[:,k]==code
                diff=(y[m,k]-z[m,k])*SCALES[k]*(1 if code==2 else -1)
                data[label]=dict(n=int(m.sum()),mean_violation=float(np.maximum(diff,0).mean()) if m.any() else None)
                multi=m&(bank.depth[:,k]>=2); diff=(y[multi,k]-z[multi,k])*SCALES[k]*(1 if code==2 else -1)
                data[label]["multistep_n"]=int(multi.sum());data[label]["multistep_violation"]=float(np.maximum(diff,0).mean()) if multi.any() else None
        metrics[name]=data
    dynamic={}
    if mode!="search":
        for kind in DYNAMIC:
            ix=[(bank.starts[i]+chosen,tag[1]) for i,(chosen,tag,status) in enumerate(bank.tags) if tag[0]==kind]
            k=2 if kind=="Stack" else 0
            for key,rows in [("all",ix),("zero",[x for x in ix if x[1]==0]),("positive",[x for x in ix if x[1]>0])]:
                ids=np.asarray([j for j,_ in rows if e[j,k]],dtype=int)
                dynamic[kind+"/"+key]=dict(n=len(ids),prediction=float(z[ids,k].mean()*SCALES[k]) if len(ids) else None,
                                            truth=float(y[ids,k].mean()*SCALES[k]) if len(ids) else None,**({"mae":float(abs(z[ids,k]-y[ids,k]).mean()*SCALES[k])} if len(ids) else {}))
    current=np.asarray(current)-old;scores=np.asarray(scores)
    return dict(tasks=metrics,dynamic=dynamic,mean_abs_score=float(abs(scores).mean()),max_abs_score=float(abs(scores).max()),
                centered_score=float(np.mean(centered)),greedy_readout_flips=flips,roots=len(bank.records),
                native_parent_chosen_logp_abs=float(abs(current).mean()))
