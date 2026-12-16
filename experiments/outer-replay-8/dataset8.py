"""Portable compact blocks, independent of the native workers. The control and treatments
share every row index, including negatives, successful revivals, deaths and ties."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import fmean
from itertools import product
import hashlib
from risk8 import *
from metrics7 import groups,mean

def targets(n,h):
    y=[1-n['won'],n['start'],n['end'],n['z'] or 0.,int(n['z'] is not None)]
    assert n['won']==int(n['end']>0) and n['net']==n['start']-n['end']
    assert 0<=y[3]<=1 and (not n['won'] or n['z'] in (1.,None))
    if h is not None:
        assert h['start']==999 and h['won']==int(h['end']>0) and h['net']==999-h['end']
        assert all(n[k]==h[k] for k in ('a','k','key','actor'))
    return y+[h['net'] if h is not None else 0.]

def index_set(data,training):
    rows=[]
    by_world=defaultdict(list)
    where=[]
    for j,b in enumerate(data):
        t=b['t']
        assert (t['g']=='train')==training
        m=len(t['moves'])
        for i,(a,k) in enumerate(product(range(m),range(t['n']))):
            n=b['N'][i]
            assert n['a']==a and n['k']==k
            y=targets(n,b['H'][i] if training else None)
            by_world[t['seed']].append(len(rows))
            rows.append(y)
            where.append((j,a))
        assert len(b['N'])==m*t['n'] and (not training or len(b['H'])==len(b['N']))
    return np.asarray(rows,np.float32),by_world,where

def sample8(by_world,rules):
    rng=np.random.default_rng(rules['draw'])
    sources=[np.asarray(by_world[s]) for s in sorted(by_world)]
    first=rng.permutation(sum(len(r) for r in sources))
    rem=rules['steps']*rules['batch']-len(first)
    assert rem>=0 and len(first)<=rules['check']*rules['batch']
    world=rng.integers(len(sources),size=rem)
    extra=np.empty_like(world)
    for j,rows in enumerate(sources):
        picked=world==j
        extra[picked]=rng.choice(rows,picked.sum())
    return np.concatenate((first,extra)).reshape(rules['steps'],rules['batch']).astype('<i8')

def scale8(y):
    return max(20.,float(np.sqrt(np.mean(y[:,5].astype(float)**2))))

def build_data(catalog,records,atlas,device,train):
    truth,by_world,loc=index_set(records,train)
    tasks=[r['t'] for r in records]
    pack,ix=packed(catalog,tasks,atlas,device)
    ids={h:torch.tensor([L[j][a] for j,a in loc],device=device) for h,L in ix.items()}
    return pack,ids,torch.tensor(truth,device=device),by_world,truth

def devscore(net,arm,dev,records,scale):
    pack,ix,_,_,y=dev
    high=arm in HIGH_ARMS
    pred=infer(arm,net,pack[high],scale)[ix[high].cpu().numpy()]
    i=0
    groups8=defaultdict(list)
    decisions=[]
    for b in records:
        t=b['t']
        n=len(b['N'])
        if len(t['moves'][0])==1:
            assert n==4*t['n']
            a=int(pred[i:i+n,0].reshape(4,-1)[:,0].argmin())
            outcomes=(y[i:i+n,1]-y[i:i+n,2]).reshape(4,-1).mean(1)
            groups8[t['seed'],int(t['id'].split('-')[1])].append(float(outcomes[a]))
            decisions.append(a)
        i+=n
    assert i==len(y) and decisions
    loss=fmean(fmean(fmean(v) for (w,_),v in groups8.items() if s==w) for s in sorted({w for w,_ in groups8}))
    return dict(selected_hp=loss,skips=decisions.count(3),groups=len(decisions),worlds=len(set(k[0] for k in groups8)))

def diagnostics(net,arm,train,scale):
    pack,ix,_,_,y=train
    assert arm in HIGH_ARMS
    mu,var=infer(arm,net,pack[True],scale)[ix[True].cpu().numpy()].astype(float).T
    loss=y[:,5].astype(float)
    sq=(mu**2+var-loss**2)**2
    n=int(np.ceil(.01*len(sq)))
    high=np.argsort(-loss,kind='stable')[:n]
    return dict(mu_rmse=float(np.sqrt(np.mean((mu-loss)**2))),q_rmse=float(np.sqrt(sq.mean())),
        negative_variance=int((var<0).sum()),top_n=n,top_loss_share=float(sq[high].sum()/max(1e-10,sq.sum())),
        death_loss_share=float(sq[loss==999].sum()/max(1e-10,sq.sum())))
