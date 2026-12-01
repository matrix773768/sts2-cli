"""Public phase-conditioned heads and strict FP32 PPO for native REP-5 rollouts."""
import copy
import math
from pathlib import Path
import sys
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"Curriculum"))
from session import prior, boot, save, read, Workers, run_jobs, EXP, DEV
from rollout import Rollout

class Heads:
    """Install output projections while preserving the frozen encoder implementation."""
    def __init__(self, net):
        self.net = net
        inherited=net.emb.weight.detach()
        net.emb=nn.Embedding.from_pretrained(F.pad(inherited,(0,0,0,11)),freeze=False)
        for name in ("actor","logit","critic","value"):
            setattr(net,"outside_"+name,copy.deepcopy(getattr(net,name)))
        net.future=nn.Linear(64,5).cuda()
        net.readout=nn.Linear(5,1).cuda()
        nn.init.zeros_(net.readout.weight)
        nn.init.zeros_(net.readout.bias)
        net.classes=nn.Linear(64,3*128).cuda()
        net.outcome=nn.Linear(64,2).cuda()
        net.actor.register_forward_hook(self.actor)
        net.logit.register_forward_hook(self.score)
        net.critic.register_forward_hook(self.critic)
        net.value.register_forward_hook(self.value)

    def actor(self,module,args,out):
        return torch.where(self.action_phase,self.net.outside_actor(args[0]),out)

    def score(self,module,args,out):
        self.future=self.net.future(args[0])
        return torch.where(self.action_phase,self.net.outside_logit(args[0])/self.temperature,
                           out+self.net.readout(self.future.detach()))

    def critic(self,module,args,out):
        return torch.where(self.phase,self.net.outside_critic(args[0]),out)

    def value(self,module,args,out):
        self.classes=self.net.classes(args[0]).reshape(-1,3,128)
        self.outcome=self.net.outcome(args[0])
        return torch.where(self.phase,self.net.outside_value(args[0]),out)

    def forward(self,d,group,temperature):
        self.phase=(group==1)[:,None]
        self.action_phase=self.phase[d["action_owner"]]
        self.temperature=temperature
        return self.net(d,direct_actor=True,ordered_pool=True)

def credit(ep,meta):
    """All admitted episodes have genuine terminal outcomes."""
    if meta["status"] not in ("Victory","Death","BattleVictory") or not meta["valid"]:
        raise ValueError("missing terminal/bootstrap contract")
    n=len(ep)
    facts=np.asarray(meta["facts"],dtype=float)
    if len(facts)!=n or n!=len(meta["acts"]): raise ValueError("trajectory facts")
    v=np.array([d[6] for d in ep]+[0.])
    rewards=np.array([d[7] for d in ep])
    if abs(rewards.sum()-meta["reward"])>1e-4: raise ValueError("reward sum")
    inc=np.array([d[0][0]==prior.COMBAT for d in ep])
    specialist=meta["task"]=="C"
    if specialist and not inc.all(): raise ValueError("specialist task scope")
    adv=np.zeros(n)
    aux=np.zeros((n,7))
    cuts=set()
    spans=[]
    i=0
    while i<n:
        if not inc[i]:
            i+=1
            continue
        j=i+1
        while j<n and inc[j] and np.array_equal(facts[i,:2],facts[j,:2]): j+=1
        stop=j
        while stop<n and not (inc[stop] or facts[stop,2]): stop+=1
        if stop<n and not specialist:
            cuts.add(stop)
            spans.append((i,j,int(meta["acts"][i])))
        won=(j<n or meta["status"]!="Death")
        end_hp=facts[j,3] if j<n else meta["final_hp"] if won else 0
        for t in range(i,j):
            e=min(t+12,j)
            hp=facts[e,3] if e<j else end_hp
            left=facts[e,5] if e<j else 0. if won else facts[j-1,5]
            aux[t]=[float(won),np.clip((facts[t,3]-end_hp)/max(1,facts[t,4]),-1,1),
                    rewards[t:e].sum()+v[e]-v[t],(hp-facts[t,3])/max(1,facts[t,4]),
                    left-facts[t,5],float(e==j and won),float(e==j and not won)]
        i=j
    tail=0.
    for i in reversed(range(n)):
        tail=adv[i]=rewards[i]+v[i+1]-v[i]+.95*tail
        if i in cuts: tail=0.
    j=n
    tail=0.
    for i in reversed(np.flatnonzero(~inc)):
        tail=adv[i]=rewards[i:j].sum()+v[j]-v[i]+.95*tail
        j=i
    for i,d in enumerate(ep):
        d[8]=adv[i]
        d.extend((meta["task"],meta["acts"][i],aux[i]))
    return [(ep[i:j],act) for i,j,act in spans]

def center(spans):
    report={}
    for act in (1,2,3):
        subset=[rows for rows,a in spans if a==act]
        if not subset: continue
        mean=float(np.mean([rows[-1][8] for rows in subset]))
        report[act]=[len(subset),mean]
        if len(subset)>=32:
            for rows in subset:
                for i,d in enumerate(reversed(rows)): d[8]-=.95**i*mean
    return report

def update(heads,opt,data,sd,temperature,warm=False,*,corpus=None,candidate_loss=None,future_slots=None):
    net=heads.net
    for d in data:
        r=d[1]
        if d[9] not in ("A","B","C") or not np.isfinite([d[5],d[6],d[7],d[8],*d[11]]).all():
            raise ValueError("nonfinite rollout or unknown task")
        if (not 0<=d[4]<r.m or (np.diff(r.act[:,2])<=0).any() or r.act[0,2]<0 or
            ((r.act[:,:2]!=np.iinfo(np.int32).min)&((r.act[:,:2]<0)|(r.act[:,:2]>=r.n))).any()):
            raise ValueError("physical menu binding")
    if corpus is None:
        corpus=Rollout([d[1] for d in data],net.mode,"cuda",True,False)
    def tensor(a):return torch.as_tensor(a,device="cuda")
    group=tensor([2 if d[9]=="C" else int(d[0][0]!=prior.COMBAT) for d in data])
    act=tensor([d[4] for d in data])
    old,val,adv=[tensor(np.asarray([d[k] for d in data],np.float32)) for k in (5,6,8)]
    target=val+adv
    labels=tensor(np.asarray([d[11] for d in data],np.float32))
    for g in range(3):
        mask=group==g
        if mask.any():
            a=adv[mask]
            adv[mask]=(a-a.mean())/(a.std(unbiased=False)+1e-8)
    def forward(idx):
        d=corpus.select(idx)
        sub=idx.cuda()
        g=group[sub]
        menu=d["menu_norm"].flatten().long()
        chosen=act[sub]+menu.cumsum(0)-menu
        logits,lp,v,_=heads.forward(d,g,temperature)
        for x in (logits,lp,v,heads.classes,heads.future,heads.outcome):
            if not x.isfinite().all(): raise FloatingPointError("nonfinite forward")
        ent=lp.new_zeros(len(idx)).index_add_(0,d["action_owner"],-lp.exp()*lp)
        return sub,g,lp[chosen],v.gather(1,(g==2).long()[:,None]).flatten(),ent,chosen
    parity=0.
    net.eval()
    with torch.no_grad():
        for idx in torch.arange(len(data)).split(384):
            sub,g,lp,v,_,_=forward(idx)
            parity=max(parity,(lp-old[sub]).abs().max().item(),(v-val[sub]).abs().max().item())
    if not parity<4e-5: raise ValueError(f"native replay parity {parity}")
    stats=[]
    totals=np.zeros((3,3),dtype=np.float64)
    net.train()
    edges=torch.linspace(-2.5,8.,129,device="cuda")
    for epoch in range(2):
        ep_kl=[]
        for idx in torch.randperm(len(data)).split(768):
            opt.zero_grad(set_to_none=True)
            sub,g,lp,v,ent,chosen=forward(idx)
            lr=lp-old[sub]
            ratio=lr.exp()
            pg=-torch.minimum(ratio*adv[sub],ratio.clamp(.8,1.2)*adv[sub]).mean()
            mse=(v-target[sub]).square().mean()
            cdf=((edges-target[sub,None].clamp(-2.5,8))/(math.sqrt(2)*.75*(10.5/128))).erf()
            soft=cdf.diff(dim=1)
            soft=soft/soft.sum(1,keepdim=True)
            hl=-(soft*heads.classes[torch.arange(len(idx),device="cuda"),g].log_softmax(1)).sum(1).mean()
            mask=g!=1
            aux=v.new_zeros(())
            future=aux
            if mask.any():
                y=labels[sub[mask]]
                pred=heads.outcome[mask]
                aux=.25*F.binary_cross_entropy_with_logits(pred[:,0],y[:,0])+F.mse_loss(pred[:,1],y[:,1])
                if len(y)>16:
                    with torch.no_grad(): sd.lerp_(y[:,2:].std(0,unbiased=False).clamp_min(.001),.01)
                residual=(heads.future[chosen[mask]]-y[:,2:])/sd
                if future_slots is not None:
                    residual=residual[:,future_slots]
                future=residual.square().mean()
            loss=.5*mse+.05*hl+aux+.05*future
            if candidate_loss is not None:
                loss=loss+candidate_loss(heads,idx)
            if not warm: loss=loss+pg-(ent*torch.where(g==1,.05,.01)).mean()
            loss.backward()
            gn=nn.utils.clip_grad_norm_(net.parameters(),1.,error_if_nonfinite=True)
            opt.step()
            if not all(p.isfinite().all() for p in net.parameters()):raise FloatingPointError("Adam")
            kl=(ratio-1-lr).mean().item()
            with torch.no_grad():
                for k in range(3):
                    select=g==k
                    totals[k]+=[select.sum().item(),ent[select].sum().item(),(ratio-1-lr)[select].sum().item()]
            ep_kl.append((kl,len(idx)))
            stats.append([x.item() for x in (pg,mse,hl,aux,future,ent.mean(),gn)]+[kl,len(idx)])
        if np.mean([k for k,_ in ep_kl])>1.5*.03:break
    return dict(parity=parity,epochs=epoch+1,steps=len(stats),metrics=dict(zip(
        ("policy","mse","class_ce","combat_aux","future_mse","entropy","grad_norm","kl"),
        np.average(np.asarray(stats)[:,:-1],axis=0,weights=np.asarray(stats)[:,-1]))),
        groups={k:dict(decisions=int(n),entropy=e/max(1,n),kl=kl/max(1,n))
                for k,(n,e,kl) in zip(("full_combat","outside","specialist"),totals)},
        peak_gpu_bytes=torch.cuda.max_memory_allocated())

