"""Frozen inferential core. Direction 0 means A discovers and B values."""
import numpy as np
from functools import lru_cache
from rules11 import factors
SEQUENCE=(('M8','X8'),('M8','history'),('L8','M2'))
SEED=110001
B=10000
@lru_cache(None)
def draws(n):
    return np.random.Generator(np.random.PCG64(SEED)).integers(n,size=(B,n))
def paired(x):
    # Input is one scalar per world, in increasing numerical world order.
    x=np.asarray(x,dtype=np.float64)
    assert x.ndim==1 and np.isfinite(x).all()
    n=len(x)
    assert n>0
    lo,hi=np.quantile(x[draws(n)].mean(axis=1),[.025,.975])
    i=int(np.argmax(abs(x)))
    loo=((x.sum()-x)/(n-1)) if n>1 else [None]
    return dict(n=n,delta=float(x.mean()),lo=float(lo),hi=float(hi),
        plus=int(sum(x>1.e-10)),minus=int(sum(x< -1.e-10)),ties=int(sum(np.abs(x)<=1.e-10)),
        index=i,peak=float(x[i]),without=loo[i],loo_min=min(loo),loo_max=max(loo))
def sequence(summary):
    allowed=True
    stages=[]
    for a,b in SEQUENCE:
        r=summary[a,b]
        gate=bool(r['lo']>0 and r['AtoB']>0 and r['BtoA']>0)
        confirm=allowed and r['n']>=24
        stages.append(dict(method=a,control=b,confirmatory=confirm,passed=confirm and gate,numeric=gate))
        allowed=confirm and gate
    return stages

def split(y):
    q,a,r=factors(y)
    return np.stack((y,a,r))
def variability(x,y):
    u,v=split(x),split(y)
    u[:2]-=x.mean()
    v[:2]-=y.mean()
    out={}
    for name,arr in [('cross',u*v),('noise',((u-v)/2)**2),('observed',((u+v)/2)**2)]:
        z=arr.mean(1)
        assert abs(z[0]-z[1]-z[2])<1.e-7
        for tag,n in zip(('total','U','R'),z):out[name+'_'+tag]=float(n)
    for t in ('total','U','R'):
        assert abs(out['observed_'+t]-out['cross_'+t]-out['noise_'+t])<1.e-7
    return out

def within(act,x,y,floor=None):
    # Rows are independent worlds. Draws give an additional leading dimension.
    x=np.asarray(x,dtype=float)/5
    def demean(a):
        z=np.zeros_like(x)
        for i in np.unique(act):
            sub=(act==i)
            z[...,sub]=a[...,sub]-a[...,sub].mean(-1,keepdims=True)
        return z
    dx=demean(x);dy=demean(y)
    def divide(a,b):
        return np.divide(a,b,out=np.full_like(b,np.nan),where=b>1.e-10)
    if floor is not None:
        f=demean(floor)
        slope=divide((f*dx).sum(-1),(f*f).sum(-1))
        dx=dx-f*slope[...,None]
    return divide((dx*dy).sum(-1),(dx*dx).sum(-1))
def regression(act,n,y,floor=None):
    act,n,y=map(np.asarray,(act,n,y))
    if floor is not None:floor=np.asarray(floor)
    rng=np.random.Generator(np.random.PCG64(SEED))
    b=np.zeros((B,len(n)),int)
    for a in np.unique(act):
        j=np.where(act==a)[0]
        b[:,j]=rng.choice(j,size=(B,len(j)))
    slope=within(act,n,y,floor)
    dist=within(act,n[b],y[b],None if floor is None else floor[b])
    ok=dist[np.isfinite(dist)]
    loo=[]
    for i in range(len(n)):
        rule=np.arange(len(n))!=i
        if rule.any():
            v=within(act[rule],n[rule],y[rule],None if floor is None else floor[rule])
            if np.isfinite(v):loo.append(float(v))
    lo,hi=np.quantile(ok,[.025,.975]) if len(ok) and np.isfinite(slope) else (None,None)
    return dict(n=len(n),slope=float(slope) if np.isfinite(slope) else None,lo=lo,hi=hi,
                invalid=B-len(ok),loo_min=min(loo,default=None),loo_max=max(loo,default=None),loo_invalid=len(n)-len(loo))
