"""Shared statistical conventions. All resamples draw original worlds, never action rows."""
from base13 import *
REPS=10000
@lru_cache(4)
def weights(n):
    return np.random.Generator(np.random.PCG64(130012)).multinomial(n,np.ones(n)/n,size=REPS).astype(float)/n
def interval(x):
    return np.quantile(x,[.025,.975],axis=0)
def rmse(q):
    return float(np.sqrt(q)) if q>=0 else None
def combine(world,v):
    order,groups=ordered(world)
    return np.stack([v[world==s].mean(0) for s in order])
def single():
    d=load(verified(12,'panel.npz'))
    items=read(OUT/'inputs0.json.gz')
    pred=load(OUT/'scores0.npz')
    assert list(pred['models'])==ARMS
    assert all(row['seed']==s and row['slot']==k and row['history']==a
           for row,s,k,a in zip(items,d['world'],d['slot'],d['history'],strict=True))
    sel=pred['prediction'].mean(1).argmin(-1)
    for k,name in enumerate(d['models']):
        assert (sel[:,ARMS.index(name)]==d['selection'][:,k]).all()
    bad={s for s,y in zip(d['world'],d['net']) if not np.isfinite(y).all()}
    assert bad=={1841300213}
    keep=np.array([s not in bad for s in d['world']])
    items=[u for u,ok in zip(items,keep) if ok]
    obs=d['net'][keep].mean(-1).transpose(0,2,1,3)
    dead=d['dead'][keep].mean(-1).transpose(0,2,1,3)
    p=pred['prediction'][keep]
    world=d['world'][keep]
    assert obs.shape==(288,2,2,4) and len(set(world))==163
    assert p.shape==(288,2,7,3,4)
    return items,world,obs,p,dead
def signed(x,y):
    return .5+.5*np.sign(x)*np.sign(y)
def corrected(p,mid,half):
    return np.square(p-mid)-np.square(half)
def evaluate(w,x):
    return (w@x.reshape(len(x),-1)).reshape(len(w),*x.shape[1:])
def tests():
    u=np.array([-1.,0.,3.])
    a=np.array([0.,2.,-3.])
    b=np.array([3.,-2.,3.])
    np.testing.assert_allclose(corrected(u,(a+b)/2,(a-b)/2),(u-a)*(u-b))
    assert rmse(-1.) is None and rmse(0.)==0
    assert signed(0,1)==signed(-1,0)==.5 and signed(-1,-1)==1
    p=np.arange(84,dtype=float)[None,:]
    assert all(idx.item()==0 for idx in choose(p).values())
    v=combine(np.array([3,2,3]),np.array([[1.,2.],[5.,1.],[2.,0.]]))
    np.testing.assert_array_equal(v,[[5.,1.],[1.5,1.]])
if __name__=='__main__':tests()
