"""Reference planning arithmetic and paired expected-loss diagnostics for RP13B.
Python 3.10+, NumPy. This module is independent of engine and training code.
"""
import argparse
import numpy as np

# high menu count, held-out world slots, triple slots, steps per run
TIERS = {'L':(23992,160,24,4499), 'M':(17994,128,16,4499),
         'S':(11996,128,16,4499), 'D':(11996,96,8,4499)}


def budget(tier, *, train_fps, single_fps, triple_fps, step_s,
           overhead_s, used_s, seal_s, free_gb, fixed_gb, kb_per_fight):
    """All rates and costs are user-supplied conservative estimates. Decimal GB."""
    hi,n,t,steps=TIERS[tier]
    sizes=[2999,5998,11996]+([hi] if hi>11996 else [])
    train=(hi-11996)*4
    single=n*64
    triple=t*1024
    runs=len(sizes)*3
    work=train/train_fps+single/single_fps+triple/triple_fps+step_s*steps*runs
    total=used_s+work+overhead_s+seal_s
    gb=fixed_gb+(train+single+triple)*kb_per_fight/1e6
    remain=free_gb-gb-2-1
    return dict(tier=tier,labels=[4*m for m in sizes],fits=runs,
                new_train=train,held_bound=single,triple_bound=triple,
                total_s=round(total,1),peak_new_GB=round(gb,3),
                free_after_reserves_GB=round(remain,3),
                feasible=total<=10800 and remain>=110)


def aggregate(a,world):
    ids,inv,n=np.unique(world,return_inverse=True,return_counts=True)
    z=np.zeros((len(ids),)+a.shape[1:],float)
    np.add.at(z,inv,a)
    return z/n.reshape((-1,)+(1,)*(a.ndim-1))


def measure(pred,y,world):
    """pred [root,model,init,enemy,path], y [root,fold,enemy,path,key].
    Input is already filtered to complete worlds by a separately audited manifest.
    Positive X_saving = uniform minus predicted argmin realized loss (one choice per enemy).
    """
    pred,y,world=np.asarray(pred,float),np.asarray(y,float),np.asarray(world)
    if pred.ndim!=5 or y.ndim!=5 or world.shape!=(len(pred),):
        raise ValueError('shape')
    r,m,s,e,p=pred.shape
    if y.shape[:4]!=(r,2,e,p) or min(r,m,s,e,p,y.shape[-1])<1:
        raise ValueError('axis mismatch')
    if not (np.isfinite(pred).all() and np.isfinite(y).all()):
        raise ValueError('incomplete or nonfinite panel')
    mean=y.mean(-1)
    a,b=(pred-mean[:,i,None,None] for i in [0,1])
    # All following quantities are computed per enemy and initialization first.
    mse=(a*b).mean(-1)
    common=a.mean(-1)*b.mean(-1)
    local=((a-a.mean(-1,keepdims=True))*(b-b.mean(-1,keepdims=True))).mean(-1)
    if not np.allclose(mse,local+common):
        raise ArithmeticError('decomposition')
    fold=np.stack([(a*a).mean(-1),(b*b).mean(-1)],axis=-1)
    selected=pred.argmin(-1)
    obs=mean.mean(1)[:,None,None]
    saving=obs.mean(-1)-np.take_along_axis(obs,selected[...,None],axis=-1)[...,0]
    return {k:aggregate(z.mean((2,3)),world) for k,z in
            [('mse',mse),('common',common),('local',local),('A',fold[...,0]),
             ('B',fold[...,1]),('X_saving',saving)]}


def paired_gain(z,small,large,seed=130013):
    """Input: world x model. Use for error, negate saving before calling."""
    d=z[:,small]-z[:,large]
    rng=np.random.default_rng(seed)
    vals=rng.choice(d,(10000,len(d)),replace=True).mean(1)
    return (float(d.mean()),*map(float,np.quantile(vals,[.025,.975])))


def test():
    rng=np.random.default_rng(20)
    for paths in (4,64):
        y=rng.integers(0,81,(6,2,2,paths,4))
        p=rng.normal(50,9,(6,3,3,2,paths))
        w=np.array([1,1,2,3,4,4])
        z=measure(p,y,w)
        f=y.mean(-1)
        truth=f.mean(1)[:,None,None]
        ref=((p-truth)**2-np.diff(f,axis=1)[:,0,None,None]**2/4).mean((2,3,4))
        assert np.allclose(aggregate(ref,w),z['mse'])
        assert np.allclose(measure(p+10,y,w)['local'],z['local'])
        assert np.allclose(measure(p+10,y,w)['X_saving'],z['X_saving'])
        assert np.allclose(paired_gain(z['mse'],1,1),0)
        assert np.allclose(measure(p,y[:,::-1],w)['mse'],z['mse'])
        assert np.allclose(measure(p*0+80,y*0+80,w)['mse'],0)
    print('Self-test passed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test',action='store_true')
    keys=('train_fps','single_fps','triple_fps','step_s','overhead_s','used_s',
          'seal_s','free_gb','fixed_gb','kb_per_fight')
    for k in keys:
        parser.add_argument('--'+k,type=float)
    a=parser.parse_args()
    if a.test:
        test()
    else:
        params={k:getattr(a,k) for k in keys}
        if any(x is None or not np.isfinite(x) or x<0 for x in params.values()):
            parser.error('all cost and timing inputs required, finite and nonnegative')
        if min(a.train_fps,a.single_fps,a.triple_fps,a.step_s,a.kb_per_fight)<=0 or a.seal_s<1200:
            parser.error('rates, storage/fight and step time must be positive, seal >=1200')
        for tier in TIERS:
            print(budget(tier,**params))
