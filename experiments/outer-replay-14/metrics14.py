"""Historical-panel diagnostics in HP. Axis order is world, readout, initialization, enemy, endpoint."""
import numpy as np
from functools import lru_cache
import itertools
SEEDS=(91061,92317,93871)
@lru_cache(24)
def bootstrap(n):
    return np.random.Generator(np.random.PCG64(140014)).integers(0,n,(10000,n))
def interval(x):
    x=np.asarray(x,dtype=float)
    assert x.ndim==1 and len(x) and np.isfinite(x).all()
    if len(x)==1:return float(x[0]),None,None
    lo,hi=np.quantile(x[bootstrap(len(x))].mean(1),[.025,.975])
    return float(x.mean()),float(lo),float(hi)
def greedy(p):
    a=p[...,:4].argmin(-1)
    def advance(z,j):
        v=np.take_along_axis(z,4*j[...,None]+np.arange(4),axis=-1)
        return 4*j+v.argmin(-1)
    b=advance(p[...,4:20],a)
    return advance(p[...,20:],b)
def direction(x,y):return (1.+np.sign(x)*np.sign(y))*.5
def summarize(pred,y,dead=None,detail=True):
    n,m,r,e,l=pred.shape
    assert r==3 and e==2 and l in (4,84)
    k=4 if l==4 else 64
    assert y.shape[:4]==(n,2,2,k) and np.isfinite(y).all() and np.isfinite(pred).all()
    a,b=[y[:,i].mean(-1)[:,None,None] for i in range(2)]
    mid=(a+b)*.5
    pred=pred.astype(float,copy=False)
    p=pred[...,-k:]
    ensemble=pred.mean(2,keepdims=True)
    diff=p-ensemble[...,-k:]
    offset=diff.mean(-1,keepdims=True)
    x=p.argmin(-1)
    # Keep the two choices of averaging operator separate.
    ext=np.concatenate((pred,ensemble),2)
    est=ext[...,-k:]
    left=est-a;right=est-b
    choice=est.argmin(-1)
    def pick(y,i):return np.take_along_axis(y,i[...,None],-1)[...,0]
    raw=dict(mse=(left*right).mean(-1),common=left.mean(-1)*right.mean(-1),
       local=((left-left.mean(-1,keepdims=True))*(right-right.mean(-1,keepdims=True))).mean(-1),
       bias=(est-mid).mean(-1),foldA=(left**2).mean(-1),foldB=(right**2).mean(-1),
       x=pick(mid,choice),xA=pick(a,choice),xB=pick(b,choice),span=np.ptp(est,axis=-1),
       gap=np.diff(np.sort(est,axis=-1)[...,:2],axis=-1)[...,0],uniform=mid.mean(-1))
    raw['saving']=raw['uniform']-raw['x']
    if k==64:
        g=greedy(ext)
        raw.update(g=pick(mid,g),x_over_g=pick(mid,g)-raw['x'],gx_same=g==choice,
                   top4=np.take_along_axis(mid,np.argsort(est,kind='stable',axis=-1)[...,:4],axis=-1).mean(-1))
    if dead is not None:
        assert dead.shape==y.shape
        raw.update(all_dead=dead.all((1,3,4))[:,None,None],death=dead.mean((1,3,4))[:,None,None])
    i,j=np.triu_indices(k,1)
    f=a[...,i]-a[...,j];g=b[...,i]-b[...,j]
    truth=(f+g)*.5
    raw.update(repeat=direction(f,g).mean(-1),non_tie=(truth!=0).mean(-1),actual_span=np.ptp(mid,axis=-1))
    # Work in small readout slices so 2016 path pairs never fill a whole all-step tensor.
    ranks=[];big=[];repeat=[]
    for u in range(m):
        t=est[:,u:u+1]
        dd=np.take(t,i,-1)-np.take(t,j,-1)
        ranks.append(direction(dd,truth).mean(-1))
        if detail:
            numerator=denominator=coherent=0.
            for select,test in [(f,g),(g,f)]:
                ok=np.abs(select)>15
                num=ok.sum(-1)
                numerator=numerator+(direction(dd,test)*ok).sum(-1)/np.maximum(num,1)
                coherent=coherent+(direction(select,test)*ok).sum(-1)/np.maximum(num,1)
                denominator=denominator+(num>0)
            big.append(np.where(denominator>0,numerator/np.maximum(1,denominator),np.nan))
            repeat.append(np.where(denominator>0,coherent/np.maximum(1,denominator),np.nan))
    raw.update(rank=np.concatenate(ranks,1))
    if detail:raw.update(big_rank=np.concatenate(big,1),big_repeat=np.concatenate(repeat,1))
    raw={key:np.broadcast_to(t,choice.shape) for key,t in raw.items()}
    individual={key:t[:,:,:3] for key,t in raw.items()}
    values={key:t.mean(2) for key,t in individual.items()}
    values.update({'ensemble_'+key:t[:,:,3] for key,t in raw.items() if key not in
                  ('uniform','all_dead','death','non_tie','actual_span','repeat','big_repeat')})
    values.update(spread=(diff**2).mean((2,4)),spread_common=(offset**2).mean((2,4)),
        spread_local=((diff-offset)**2).mean((2,4)),
        seed_switch=np.mean([x[:,:,a]!=x[:,:,b] for a,b in itertools.combinations(range(3),2)],axis=0))
    for key,spread in [('mse','spread'),('common','spread_common'),('local','spread_local')]:
        np.testing.assert_allclose(values[key],values['ensemble_'+key]+values[spread],atol=1e-9,rtol=0)
    for key in ('','ensemble_'):
        np.testing.assert_allclose(values[key+'common']+values[key+'local'],values[key+'mse'],atol=1e-9,rtol=0)
    np.testing.assert_allclose(values['spread'],values['spread_local']+values['spread_common'],atol=1e-9,rtol=0)
    return values,individual,choice
def readouts(runs,stops,z,point):
    packed={}
    for i,(pool,s,arm) in enumerate(runs):
        for k,group in enumerate('AC' if arm=='A' else 'BD'):
            position=point if point!='early' else stops[pool,s,group]
            packed.setdefault(pool+'/'+group,{})[s]=z[i,position,k]
    names=list(packed)
    p=np.stack([np.stack([packed[name][s] for s in SEEDS],axis=1) for name in names],axis=1)
    return names,p
def pairs(names):
    terms=[]
    for pool in ('full','half'):
        for a,b in [('A','D'),('A','B'),('A','C'),('B','D'),('C','D')]:
            terms.append((pool+'/'+a,pool+'/'+b))
    for g in 'ABCD':terms.append(('half/'+g,'full/'+g))
    for salt in ('1401','1402'):
        for g in 'DB':terms.append(('dense'+salt+'/'+g,'wide'+salt+'/'+g))
    return [(a,b,names.index(a),names.index(b)) for a,b in terms if a in names and b in names]
