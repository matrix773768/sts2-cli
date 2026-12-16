"""BV64 kernels and the public query adapter. No task directory, source seed, result, or label lookup."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from functools import lru_cache
import sys,json,gzip,hashlib
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'engine/BuildValue'))
from model_bv import BV64,BuildEncoder,D
from bv_features import Codec,slug,token,QUERY_CTX
from enemy_features import ENEMY_NUM

ENERGY=set('WhisperingEarring SpikedGauntlets BlessedAntler Sozu BloodSoakedRose PhilosophersStone Ectoplasm PrismaticGem VelvetChoker'.split())
INSTANCE='kind level card_type target cost base_cost cost_modifiers damage block replay tags keywords affliction enchantments variables'.split()
RES=['h','cap','gold','belt','energy','tail','fairy','cards','relic_count','act','ascension','under']
ARMS=('resource','plain','progress','transfer')
def inputs(state,hp):
    """Prediction instant: after stipulated HP/belt, before opening effects and before shuffling."""
    h=state['max'] if hp=='full' else hp
    assert type(h) is int and 0<h<=state['max'] and state['ascension']==10
    rel=sorted([list(x) for x in state['native_counters']],key=slug)
    pot=sorted([i,k] for i,k in zip(state['potion_slots'],state['potions'],strict=True) if k=='FairyInABottle')
    energy=3+sum(bool(active and (k in ENERGY or k=='PumpkinCandle' and (n or 0)>0)) for k,n,active in rel)
    cards=sorted([{k:c[k] for k in INSTANCE} for c in state['deck']],key=slug)
    return dict(deck=cards,relics=rel,fairy=pot,cap=state['max'],hp=h,act=state['act'],gold=state['gold'],
        belt=state['belt'],energy=energy,ascension=10,under=int(state['region']=='Underdocks'),
        tail=int(any(k=='LizardTail' and n==0 and a for k,n,a in rel)))

def resource(s):
    return [s['hp']/100,s['cap']/100,s['gold']/250,s['belt']/4,s['energy']/4,s['tail'],len(s['fairy']),
            len(s['deck'])/25,len(s['relics'])/12,s['act']/3,1.,s['under']]

def assemble(u,moves):
    s=deepcopy(u['start'])
    for m,i in zip(u['menus'],moves,strict=True):
        if not (type(i) is int and 0<=i<=3):
            raise ValueError('invalid reward choice')
        card=m['options'][i]['stored']
        assert (card is None)==(i==3)
        if card is not None:
            s['deck'].append(card)
    return s

def initial_roster(rows):
    """Only the engineering split contributes spawn data. No conditional lineup at query time."""
    counts=[]
    support={}
    for run in rows:
        roster=[(n,m) for n,h,m in run if n!='Wuppy']
        counts.append(len(roster))
        for j,(n,m) in enumerate(roster):
            support.setdefault((j,n),[]).append(m)
    return dict(names=[[j,n,len(v)/len(rows),float(np.mean(v)),min(v),max(v)] for (j,n),v in sorted(support.items())],
        roster=[float(x)/4 for x in (np.mean(counts),min(counts),max(counts),np.std(counts))])

def prior(g):
    codes=[]
    v=np.zeros((len(g['names']),ENEMY_NUM),np.float32)
    for i,(slot,kind,mass,hp,low,high) in enumerate(g['names']):
        codes.append([token('enemy/'+kind),token(f'slot/{slot}'),token('condition/registry_only')])
        v[i,:6]=[hp/100,low/100,high/100,0.,mass,slot/5]
    return np.asarray(codes,np.int32),v,np.asarray(g['roster'],np.float32)

class Batch7:
    def __init__(self,items,atlas,device):
        c=Codec()
        lookup={}
        features=[]
        builds=[]
        self.items=items
        self.groups={}
        priors={e:prior(g) for e,g in atlas.items()}
        qmap={}
        qi=[]
        for i,(s,e) in enumerate(items):
            # Includes all upstream resources, even for fields that bypass the card attention.
            ident=slug(s)
            if ident not in lookup:
                key=len(c.builds)
                ids=[c.add_entity(0,x['kind'],slug(x),None,None) for x in s['deck']]
                ids.extend(c.add_entity(1,k if active else k+'#inactive','{}',n,None) for k,n,active in s['relics'])
                ids.extend(c.add_entity(2,k,'{}',None,pos) for pos,k in s['fairy'])
                c.builds.append(ids)
                lookup[ident]=key
                features.append(resource(s))
            builds.append(lookup[ident])
            self.groups.setdefault(lookup[ident],[]).append(i)
            ctx=[s['hp']/100,s['cap']/100,s['hp']/s['cap'],s['gold']/250,s['belt']/4,1.,s['under']]
            k=(e,*ctx)
            if k not in qmap:
                qmap[k]=len(c.queries)
                c.queries.append((token('encounter/'+e),*priors[e],np.asarray(ctx,np.float32)))
            qi.append(qmap[k])
        self.core=c.arrays(device)
        self.keys=torch.tensor(builds,device=device)
        self.queries=torch.tensor(qi,device=device)
        self.res=torch.tensor(features,dtype=torch.float32,device=device)
        self.h=torch.tensor([s['hp'] for s,e in items],device=device,dtype=torch.float32)
        self.device=device
        self.encoded=len(lookup)
    def get(self,ix):
        ids=self.keys[ix]
        return self.core.builds(ids),self.res[ids],self.core.queries(self.queries[ix])
    def many(self,net,idx):
        ids=self.keys[idx]
        assert torch.all(ids==ids[:1])
        return net.multi(self.core.builds(ids[:1]),self.res[ids[:1]],
              tuple(t.unsqueeze(0) for t in self.core.queries(self.queries[idx])))[0]

class Risk64(BV64):
    def __init__(self,scalar=False):
        super().__init__()
        self.scalar=scalar
        # The new context is extra public data. The original 64-wide build and gated reader stay unchanged.
        self.condition=nn.Linear(len(RES),D,bias=False)
        self.progress=nn.Linear(48,1)
        self.dispersion=nn.Linear(48,1)
        if scalar:
            self.small=nn.Sequential(nn.Linear(D+len(RES),96),nn.LayerNorm(96),nn.SiLU(),nn.Linear(96,48),nn.SiLU())
    def encounter7(self,query):
        qtag,tag,num,roster,context=query
        active=tag[...,0]!=0
        e=self.enemy(torch.cat((self.ids(tag).sum(-2)*.4,num),-1))
        mass=num[...,4:5]*active.unsqueeze(-1)
        esum=(e*mass).sum(-2)
        eavg=esum/mass.sum(-2).clamp_min(1e-6)
        emax=e.masked_fill(~active.unsqueeze(-1),-torch.inf).amax(-2)
        emax=torch.where(torch.isfinite(emax),emax,0.)
        return self.encounter(torch.cat((self.ids(qtag),esum,eavg,emax,roster,context),-1))
    def cache(self,b,r):
        if self.scalar:
            return None,None,r
        return self.encode_build(b),self.encode_resources(b),r
    def score7(self,cached,query):
        z,summary,r=cached
        q=self.encounter7(query)
        if self.scalar:
            x=self.small(torch.cat((q,r[:,None,:].expand(-1,q.shape[1],-1)),-1))
        else:
            x=self.read_build(z,summary,q+self.condition(r)[:,None,:])
        return torch.cat((self.death(x),self.loss(x),self.dispersion(x),self.progress(x)),-1)
    def multi(self,b,r,queries):
        return self.score7(self.cache(b,r),queries)
    def forward(self,b,r,query):
        return self.multi(b,r,tuple(x[:,None] for x in query)).squeeze(1)

def units(o,h):
    p=o[...,0].sigmoid()
    m=o[...,1]*20
    v=F.softplus(o[...,2])*400
    mu=p*h+(1-p)*m
    var=(1-p)*v+p*(1-p)*(h-m).square()
    return torch.stack((p,mu,var.clamp_min(0).sqrt(),o[...,3].sigmoid(),m,v+m.square()),-1)

def losses(o,truth,progress=True):
    d,h,y,z,mask=truth.T
    alive=1-d
    loss=(h-y)/20
    bce=F.binary_cross_entropy_with_logits(o[:,0],d)
    mean=((o[:,1]-loss).square()*alive).sum()/alive.sum().clamp_min(1)
    target2=loss.square()
    estimate2=o[:,1].square()+F.softplus(o[:,2])
    moment=((estimate2-target2).square()*alive).sum()/alive.sum().clamp_min(1)
    prog=((o[:,3].sigmoid()-z).square()*mask).sum()/mask.sum().clamp_min(1)
    return bce+mean+.025*moment+(prog if progress else 0.),torch.stack((bce,mean,moment,prog))

@torch.inference_mode()
def predict(net,batch,limit=256):
    net.eval()
    return torch.cat([units(net(*batch.get(ix)),batch.h[ix]).cpu()
        for ix in torch.arange(len(batch.items),device=batch.device).split(limit)]).numpy()

class Evaluator:
    def __init__(self,net,atlas,device='cpu'):
        self.net=net.to(device).eval()
        self.atlas=atlas
        self.device=device
    @torch.inference_mode()
    def evaluate(self,build,resources,encounters):
        state=dict(build)
        for k in resources:
            if k not in {'max','gold','hp','belt','potions','potion_slots','native_counters'}:
                raise ValueError(k)
        state.update(resources)
        s=inputs(state,state['hp'])
        if not encounters or len(set(encounters))!=len(encounters):
            raise ValueError('expected distinct queries')
        pack=Batch7([(s,e) for e in encounters],self.atlas,self.device)
        pred=units(pack.many(self.net,list(range(len(encounters)))),pack.h).cpu().tolist()
        return {e:dict(death=p[0],mean=p[1],std=p[2],progress=p[3] if self.atlas[e]['known'] else None,
             support=self.atlas[e]['support']) for e,p in zip(encounters,pred,strict=True)}
