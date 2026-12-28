"""Conditional pairing and initial-world bootstrap. Each row has a world, entry and condition."""
from env5 import *
import numpy as np
from itertools import combinations
from functools import lru_cache
from statistics import fmean,median
SPLITS=('transfer','review')
def splitlist(src):
    for name in [*SPLITS,'both']:
        yield name,[r for r in src if name=='both'or r['split']==name]
def groups(rows,*keys):
    d=defaultdict(list)
    for r in rows:d[tuple(r[k]for k in keys)].append(r)
    return d
def fmt(v):return round(float(v),7)
def means(a):
    return fmt(fmean(a))if a else None
def cluster(rows,col):
    t=defaultdict(list)
    for (w,e),g in groups(rows,'world','entry').items():
        z=[q[col]for q in g if q.get(col)is not None]
        if z:t[w].append(fmean(z))
    return {w:fmean(x)for w,x in sorted(t.items())}
def stat(g,*cols):return {k:means(list(cluster(g,k).values())) for k in cols}
@lru_cache(8)
def bags(n):return np.random.default_rng(50317).integers(n,size=(10000,n),dtype='int32')
def ci(g,key='gain',prefix=''):
    w=cluster(g,key)
    if not w:return {}
    a=np.array(list(w.values()))
    r=dict(n=len(a),mean=fmt(a.mean()),win=int((a>0).sum()),loss=int((a<0).sum()),min=fmt(a.min()),max=fmt(a.max()))
    if len(a)>1:
        lo,hi=np.quantile(a[bags(len(a))].mean(1),[.025,.975])
        r.update(lo=fmt(lo),hi=fmt(hi),drop_abs=fmt(np.delete(a,abs(a).argmax()).mean()),
            drop_max=fmt((sum(a)-max(a))/(len(a)-1)))
    return {prefix+k:v for k,v in r.items()}
def times(a):
    a=np.array(a)
    return dict(n=len(a),mean=fmt(a.mean()),p50=fmt(np.median(a)),p95=fmt(np.quantile(a,.95)),worst=fmt(max(a)))
def tworef(paid,death,rank):
    # select reference on one half, compare choices on held-back conditions, swap.
    v=paid+128*death
    x,y=np.split(v,2,axis=1)
    refs=[int(x.mean(1).argmin()),int(y.mean(1).argmin())]
    alt=np.repeat(refs[::-1],v.shape[1]//2)
    t=np.arange(v.shape[1]);chosen=int(rank[0])
    alive=(death[chosen]+death[alt,t])==0
    cost=paid[chosen]-paid[alt,t]
    vals=cost[alive]
    mean=v.mean(1);hit=np.isclose(mean[rank],mean.min(),atol=1e-9,rtol=0)
    return dict(pick=chosen,a=refs[0],b=refs[1],flip=int(refs[0]!=refs[1]),
        tie=int(len(np.unique(mean))<len(mean)),swing=fmt(np.abs(x.mean(1)-y.mean(1)).mean()),
        regret=fmt(np.mean(v[chosen]-v[alt,t])),loss=fmt(vals.mean())if len(vals) else None,
        severe=fmt((vals>5).mean())if len(vals)else None,alive=int(alive.sum()),bad=int((vals>5).sum()),
        reversed=int((death[chosen]>death[alt,t]).sum()),saved=int((death[chosen]<death[alt,t]).sum()),
        hit1=int(hit[0]),hit3=int(hit[:3].any())if len(hit)>=3 else None,hit5=int(hit[:5].any())if len(hit)>=5 else None,
        delta=fmt(mean[chosen]-mean.min()),safer=fmt((death[alt,t]-death[chosen]).mean()),
        danger=int(death[chosen].mean()>=.5 and death.mean(1).min()<.5))
def refs(z):
    return [len({r['world']for r in z}),len({(r['world'],r['entry'])for r in z}),len(z)]
def ids(z):
    return dict(zip(('worlds','entries','roots'),refs(z)))
