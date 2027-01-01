"""Public inference. Neither the native solver nor the action decoder is imported."""
from pathlib import Path
import sys
sys.path.insert(1,str(Path(__file__).resolve().parent.with_name('combat-frontier-11')))
import public11 as prior
import numpy as np, torch, orjson, math, functools, zlib, time
from torch import nn
from torch.nn import functional as F
from questions12 import *
from collections import Counter
torch.set_num_threads(1)
def mlp(i,h,o):return nn.Sequential(nn.Linear(i,h),nn.SiLU(),nn.Linear(h,o))
OPS=('joint','maxBlock','maxDamage','minPaid','access','pay','payBoth','use','toTop','substitute','kill','pressure','grow','active')
UNITS=('block','damage','paid','indicator','incoming','power')
NQ=23
NZ=13
DIM=24
MAXT=6
def tag(s):return (zlib.crc32(s.encode())%16777213+1)/16777216.
@functools.lru_cache(2048)
def background(deck):
    # Immutable and individually addressable, never considered payable by rules.
    rows=[]
    for typ,n in Counter(deck).items():
        k,t,u,l,c,d,b=typ
        rows.append((prior.token('card'+k),12,n,0,c*.4,c*.4,d*.05,b*.05,l,t=='Attack',t=='Skill',t=='Power',u=='AllEnemies',0,0,
                     prior.token(u),prior.token(t),0,0,0,tag(k),0,0,1))
    return tuple(rows)
def static(deck):
    return background(tuple(sorted((c['kind'],c['card_type'],c['target'],c['level'],c['base_cost'],c['damage'],c['block']) for c in deck)))
def features(b,ctx):
    base,z,_=prior.project(b)
    facts=[e['kind']for e in b['enemies']]
    for zone in ('hand','top','bottom','bag','discard','exhaust','play'):
        facts.extend((v[0] if zone=='bag' else v)['kind'] for v in b[zone])
    facts.extend(k for k,v in b['powers']+b['relics']);facts.extend(b['potions'])
    if not facts:facts=['empty']
    out=[]
    for row,name in zip(base,facts,strict=True):
        x=list(row)
        if x[1]==1:x[3]=x[19]=0
        out.append((*x,tag(name),float(x[1]==7),float(x[1]==2 and x[3]==0),0))
    if b['choice']:
        for i,(k,lv,c,origin) in enumerate(b['choice'].get('options',[])):
            out.append((prior.token('card'+str(k)),13,1,i/10,0,0,0,0,int(bool(lv)),0,0,0,0,0,0,prior.token(str(origin)),0,0,0,0,tag(str(k)),0,0,0))
    out.extend(ctx)
    return out,z
@functools.lru_cache(8192)
def encode(q):
    assert q.family in range(1,7) and q.horizon in (1,2,4) and q.origin in ('current','beforeEnd')
    assert q.stop in ('pre-reveal live prefix','kill or terminal')
    assert q.policy in ('existential no potion','end then first D only')
    assert (q.origin=='current')==(q.policy=='existential no potion')
    return (q.family,1+OPS.index(q.op),q.target,1+UNITS.index(q.unit),prior.token('card'+q.subject)if q.subject else 0,
        q.damage*.1,q.block*.1,q.reserve,q.horizon*.25,q.depth/3,q.forbid&1,int(bool(q.forbid&2)),
        q.origin=='beforeEnd',q.stop=='kill or terminal',tag(q.subject) if q.subject else 0,1.)
def pack(bs,decks,questions=None,capacity=0):
    rows=[];facts=[];m=0
    for b,deck in zip(bs,decks,strict=True):
        x,z=features(b,deck)
        rows.append(x);facts.append(z);m=max(m,len(x))
    if questions is None:questions=[queries(b)for b in bs]
    x=np.zeros((len(bs),max(m,capacity),DIM),np.float32)
    q=np.zeros((len(bs),max(map(len,questions)),16),np.float32)
    for i,(obs,req)in enumerate(zip(rows,questions,strict=True)):
        x[i,:len(obs)]=obs
        if req:q[i,:len(req)]=[encode(r)for r in req]
    return x,np.array(facts,np.float32),q
def tensors(*arrays):return tuple(torch.from_numpy(x)for x in arrays)
def pool(x,valid):
    return (x*valid).sum(1)/valid.sum(1).clamp(min=1)
def attend(keys,values,mask):
    logits=torch.bmm(keys,values.transpose(1,2))/math.sqrt(keys.shape[-1])
    att=logits.masked_fill(~mask[:,None,:],-1.e4).softmax(-1)
    return torch.bmm(att,values),att
class Model(nn.Module):
    def __init__(self,w=24,arch='Cross',mode='bound',process=True):
        super().__init__()
        self.w=w;self.arch=arch;self.mode=mode;self.process=process
        self.tok=nn.Embedding(prior.SIZE,10,padding_idx=0)
        self.zone=nn.Embedding(14,5,padding_idx=0)
        self.feature=nn.Linear(43,w)
        self.player=mlp(32,w,w)
        self.local=nn.Linear(w*3,w)
        self.send=nn.Linear(w,w)
        self.recv=nn.Linear(w*2,w)
        self.gate=mlp(w*3+32,w*2,w)
        self.time=nn.Parameter(torch.randn(1,3,w)*.25)
        self.clock=nn.Linear(w,w)
        self.family=nn.Embedding(7,5,padding_idx=0)
        self.op=nn.Embedding(16,5,padding_idx=0)
        self.unit=nn.Embedding(8,4,padding_idx=0)
        self.ask=mlp(w+35,w,w)
        self.result=mlp(w,w,3)
        self.bind=mlp(2*w+3,w,w)
        self.stage=mlp(w*3,w,NZ)
        self.target=mlp(w*2,w,3)
        self.value=mlp(2*w+32+3+NZ*3+9,w*2,4)
    def entities(self,x,z,cut=False):
        ids=x[:,:,0].long();zone=x[:,:,1].long()
        keep=ids.ne(0);mass=x[:,:,2:3].clamp(0,8)*keep.unsqueeze(-1)
        p=self.player(z)
        vec=torch.cat((self.tok(ids),self.zone(zone),x[:,:,2:15].clamp(-8,8),
            self.tok(x[:,:,15:19].long()).sum(2)*.5,x[:,:,19:]),2)
        a=F.silu(self.feature(vec))
        group=torch.where(zone==1,0,torch.where(zone<=5,1,torch.where(zone<9,2,torch.where(zone==12,4,3))))
        m=(group[:,None,:]==torch.arange(5,device=x.device)[None,:,None]).float()*mass.transpose(1,2)
        regions=torch.bmm(m,a)*.15
        local=regions.gather(1,group[:,:,None].expand(-1,-1,self.w))
        if self.arch=='Full':local=attend(a,a,keep)[0]
        first=a+F.silu(self.local(torch.cat((a,local,p[:,None].expand_as(a)),2))) if self.arch!='Pool' else a
        if self.arch=='Cross'and not cut:
            updated=torch.bmm(m,first)*.15
            # Second pass consumes the new card representations, including prior region updates.
            msg,route=attend(self.send(first),updated,m.sum(2)>0)
            last=first+F.silu(self.recv(torch.cat((first,msg),2)))
        else:last=first;route=None
        total=torch.bmm(mass.transpose(1,2),last).squeeze(1)*.06
        g=self.gate(torch.cat((p,total,regions[:,4],z),1))
        win=self.time+self.clock(g)[:,None]
        ctx,address=attend(win,last,keep)
        return last,g,keep,win+ctx,first,address,route
    def forward(self,x,z,q,mask=False,override=None,cut=False):
        z=z.clamp(-8,8)
        a,g,keep,win,first,address,route=self.entities(x,z,cut)
        tar=q[:,:,2].long().clamp(0,x.shape[1]-1)
        target=a.gather(1,tar[:,:,None].expand(-1,-1,self.w))
        valid=(q[:,:,15:16]>0)&(x[:,:,1].gather(1,tar)[:,:,None]==1)
        inp=torch.cat((self.family(q[:,:,0].long()),self.op(q[:,:,1].long()),
            self.unit(q[:,:,3].long()),self.tok(q[:,:,4].long()),q[:,:,5:],target),2)
        question=self.ask(inp)
        ctx,_=attend(question,a,keep)
        latent=F.silu(question+ctx+g[:,None])
        raw=self.result(latent)
        f=torch.cat((raw[:,:,:1].sigmoid(),raw[:,:,1:]),2)
        ans=override if override is not None else f
        if self.mode in ('off','latent','aux')or mask:ans=torch.zeros_like(ans)
        if self.mode=='mean':
            combined=pool(latent,valid)
        else:
            hidden=latent if self.mode!='numbers' else latent*0
            combined=pool(self.bind(torch.cat((question,hidden,ans),2)),valid)
        if self.mode in ('off','aux') or mask:combined=combined*0
        mux=torch.cat((win,g[:,None].expand_as(win),combined[:,None].expand_as(win)),2)
        stage=self.stage(mux)
        k=min(x.shape[1],MAXT)
        per=self.target(torch.cat((a[:,None,:k].expand(-1,3,-1,-1),win[:,:,None].expand(-1,-1,k,-1)),3))
        per=per*(x[:,None,:k,1:2]==1)
        parts=torch.cat((stage.flatten(1),per.sum(2).flatten(1)),1)
        y=self.value(torch.cat((g,combined,z,pool(ans,valid),parts if self.process else parts*0),1))
        mean=z[:,:1]+y[:,:2];var=F.softplus(y[:,2:]-2.5)
        return dict(mu=mean,var=var,z=stage,target=per,f=f,raw=raw,g=g,latent=latent,a=a,
            bound=combined,first=first,address=address,route=route,win=win)
def run(m,bs,ctx,qs=None,**kw):
    return m(*tensors(*pack(bs,[ctx]*len(bs),qs)),**kw)
class Quotes:
    def __init__(self,m,mask=False):
        self.m=m.eval();self.mask=mask;self.reset()
    def reset(self):
        self.counts=Counter();self.memo={};self.audit=None
    @torch.inference_mode()
    def prices(self,bs,deck,depth):
        start=time.perf_counter_ns()
        ct=self.counts;ct['batches']+=1;ct['rows'+str(depth)]+=len(bs)
        ctx=static(deck)
        keys=[];new={}
        for b in bs:
            if b['terminal']:keys.append(None);ct['terminal']+=1;continue
            assert b['phase']=='PlayerTurnStart'
            k=(ctx,orjson.dumps(b,option=orjson.OPT_SORT_KEYS))
            keys.append(k)
            if k not in self.memo:new.setdefault(k,b)
        if new:
            items=list(new.values());qs=[queries(b) for b in items]
            x=tensors(*pack(items,[ctx]*len(items),qs))
            tick=time.perf_counter_ns();v=self.m(*x,mask=self.mask)
            vals=(v['mu'][:,0]*80).tolist()
            ct['forward_ns']+=time.perf_counter_ns()-tick
            assert all(math.isfinite(v)for v in vals)
            self.memo.update(zip(new,vals));ct['unique']+=len(new)
            ct['queries']+=sum(map(len,qs));ct['maxentities']=max(ct['maxentities'],x[0].shape[1])
        values=[b['hp']if k is None else self.memo[k] for k,b in zip(keys,bs)]
        ct['quote_ns']+=time.perf_counter_ns()-start
        if self.audit is not None:self.audit.append((depth,bs,values))
        return values

