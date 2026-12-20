"""Fixed metric definitions. Rows retain original world IDs, including both halves of any split."""
from collections import defaultdict
from bv import *
import numpy as np
import labels8
def error(y,p,mask,binary,calibration=False):
    y,p,mask=np.asarray(y),np.asarray(p),np.asarray(mask,bool)
    y,p=y[mask],p[mask]
    d=p-y
    if not len(d):return {'n':0}
    assert np.isfinite(d).all()
    r=dict(n=len(y),actual=y.mean(),pred=p.mean(),bias=d.mean(),mae=abs(d).mean(),rmse=np.sqrt((d*d).mean()))
    if binary:
        assert np.all((y>=0)&(y<=1)&(p>=0)&(p<=1))
        r['brier']=(d*d).mean()
        if calibration:
            r['bins']=[]
            for i in range(10):
                hit=np.minimum((p*10).astype(int),9)==i
                r['bins'].append([int(hit.sum()),p[hit].mean() if hit.any() else None,y[hit].mean() if hit.any() else None])
    return r
def metrics(y,p,mask,future,calibration=True):
    names=labels8.YF if future else ['net','died','survived_net','spent']
    binary=labels8.BINARY if future else [1]
    out={name:error(y[:,i],p[:,i],mask[:,i],i in binary,calibration) for i,name in enumerate(names)}
    if future:
        out['product']=error(y[:,19],p[:,17]*p[:,18],mask[:,19],True,calibration)
    return out
def ratio(x,n):
    return x/n if n else None
def group(items,fn):
    out=defaultdict(list)
    for x in items:out[fn(x)].append(x)
    return out
def subsets(items,filters):
    yield 'all',items
    for name,fn in filters.items():
        for k,rows in sorted(group(items,fn).items()):yield name+'/'+str(k),rows
def cluster(items,fn,seed=20261220,reps=4000):
    # Ratio of sums. Redraw whole ancestors, retaining all matches and folds within a world.
    by=defaultdict(list)
    for x in items:
        q=fn(x)
        if q!=None:by[x['seed']].append(float(q))
    n=len(by)
    if not n:return {'n':0,'worlds':0}
    totals=np.array([[sum(g),len(g)] for g in by.values()],float)
    total,count=totals.sum(0)
    rng=np.random.default_rng(seed)
    block=[]
    for i in range(0,reps,250):
        both=totals[rng.integers(0,n,size=(min(reps-i,250),n))].sum(1)
        block.extend((both[:,0]/both[:,1]).tolist())
    return dict(n=int(count),worlds=n,mean=float(total/count),ci=np.quantile(block,[.025,.975]).tolist())
def native(x):
    return orjson.loads(orjson.dumps(x,option=orjson.OPT_SERIALIZE_NUMPY|orjson.OPT_NON_STR_KEYS))
def filecheck(path,obj):
    obj=native(obj)
    if path.exists():
        assert load(path)==obj,path
    elif path.suffix=='.gz':save(path,obj)
    else:put(path,obj)
def summary(a):return {k:round(float(v),5) if isinstance(v,float) else v for k,v in a.items() if k!='bins'}
