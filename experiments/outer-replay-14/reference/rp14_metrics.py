"""NumPy diagnostic helpers, Python 3.10+. No calls to the simulator or trainer."""
import argparse
import hashlib
import math
from pathlib import Path
import numpy as np

TOTAL = 4499
BETA = 2**(-1/128)
FILES = {'held':'3a35b8c2fdf4858d3e7ae8dd8b5dd0d3d207a496f008b86b39780d7feb60e816',
         'transfer':'72bc0fbd2060a2b99029794ab04600d3047d93ce2a21da3996907935627dc132'}

def lr_factor(t, decay):
    """1-based absolute update number before optimizer.step(), including resumed updates."""
    if not 1 <= t <= TOTAL:
        raise ValueError('update out of range')
    if not decay or t <= 2250:
        return 1.
    return .1+.45*(1+math.cos(math.pi*(t-2250)/(TOTAL-2250)))

def numpy_ema(previous, current):
    """Reference only. Initialize from theta_0 and update after each optimizer step."""
    return previous*BETA + current*(1-BETA)

def stats(pred, loss):
    """pred: world,model,run,enemy,path. loss: world,fold,enemy,path,key.
    Aggregate across runs, never treat them as extra worlds. Inputs must be complete.
    Returns world by model by enemy arrays. X picks separately per enemy.
    """
    p=np.asarray(pred,dtype=float)
    y=np.asarray(loss,dtype=float)
    if p.ndim!=5 or y.ndim!=5 or min(*p.shape,*y.shape)<1:
        raise ValueError('expected nonempty 5D tensors')
    n,m,r,e,l=p.shape
    if y.shape[:4]!=(n,2,e,l) or not np.isfinite(p).all() or not np.isfinite(y).all():
        raise ValueError('folds, shapes or completion')
    a,b=[y[:,i,None,None].mean(-1) for i in range(2)]
    def components(f):
        u,v=f-a,f-b
        mse=(u*v).mean((2,4))
        cm=(u.mean(-1)*v.mean(-1)).mean(2)
        return mse,cm,mse-cm
    mse,cm,local=components(p)
    avg=p.mean(2,keepdims=True)
    ens,ens_cm,ens_local=components(avg)
    diff=p-avg
    spread=(diff**2).mean((2,4))
    shift=(diff.mean(-1)**2).mean(2)
    shape=((diff-diff.mean(-1,keepdims=True))**2).mean((2,4))
    def choice(f):
        return np.take_along_axis((a+b)/2,f.argmin(-1,keepdims=True),axis=-1).mean((2,4))
    if not (np.allclose(spread,shift+shape) and np.allclose(mse,ens+spread)
            and np.allclose(cm,ens_cm+shift) and np.allclose(local,ens_local+shape)):
        raise ArithmeticError('error decomposition')
    return dict(mse=mse,common=cm,local=local,ensemble_mse=ens,spread=spread,
                spread_common=shift,spread_local=shape,x=choice(p),ensemble_x=choice(avg))

def interval(small_minus_large,seed=140014):
    """Generic one-dimensional paired sample, one observation per WORLD, ordered by ID."""
    d=np.asarray(small_minus_large,dtype=float)
    if d.ndim!=1 or not d.size or not np.isfinite(d).all():
        raise ValueError('one complete vector required')
    rng=np.random.Generator(np.random.PCG64(seed))
    sim=np.concatenate([rng.choice(d,(250,len(d))).mean(1) for _ in range(40)])
    return (float(d.mean()),*map(float,np.percentile(sim,[2.5,97.5])))

def replay(base):
    for panel in FILES:
        f=base/(panel+'.npz')
        if hashlib.sha256(f.read_bytes()).hexdigest()!=FILES[panel]:
            raise ValueError('unexpected input '+str(f))
        with np.load(f,allow_pickle=False) as z:
            y=z['loss']
            p=z['pred'][...,-y.shape[-2]:]
            assert np.all(np.diff(z['world'])>0)
            assert list(z['models'][2:4])==['47984','95968']
        values=stats(p,y)
        print(panel,'47984 -> 95968, then paired reduction and world interval')
        for metric in ('mse','ensemble_mse','spread','spread_common','spread_local','local','x','ensemble_x'):
            v=values[metric].mean(-1)
            d=interval(v[:,2]-v[:,3])
            print(metric,*np.round(v.mean(0)[2:4],5),*np.round(d,5))
        if panel=='held':
            assert np.allclose(values['mse'].mean((0,2))[2:4],[42.897,46.744],atol=.002)
        else:
            assert abs((values['x'][:,2]-values['x'][:,3]).mean()-.361)<.002

def tests():
    a=np.array([lr_factor(i,True) for i in range(1,TOTAL+1)])
    assert np.all(a[:2250]==1) and np.all(np.diff(a)<=0) and np.isclose(a[-1],.1)
    assert lr_factor(4499,False)==1
    x=0.
    for _ in range(128):
        x=numpy_ema(x,1.)
    assert abs(x-.5)<1e-12
    rng=np.random.default_rng(140014)
    for l in [4,64]:
        p=rng.normal(size=(7,4,3,2,l))
        y=rng.normal(size=(7,2,2,l,4))
        d=stats(p,y)
        v=stats(p+np.array([-5.,2.,3.])[None,None,:,None,None],y)
        for name in ['local','x','spread_local','ensemble_mse']:
            assert np.allclose(d[name],v[name])
        assert np.allclose(stats(p,y[:,::-1])['mse'],d['mse'])
        assert np.allclose(stats(p*0+80,y*0+80)['mse'],0)
    print('math checks passed')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--rp13b',type=Path)
    args=parser.parse_args()
    tests()
    if args.rp13b:
        replay(args.rp13b)
