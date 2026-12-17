"""NumPy reference for RP15. Scores are expected losses. No simulator access."""
from pathlib import Path
import argparse
import numpy as np

def plan(levels, horizon, first=None):
    """levels[d-1][...,j] = score after d actions with base-4 prefix j.
    Returns the final base-4 index. Pass first=5,horizon=3 for H53.
    At each decision only the chosen horizon endpoint scores are accessed.
    """
    n = len(levels)
    if n not in (3, 5) or not 1 <= horizon <= n or (first is not None and not 1 <= first <= n):
        raise ValueError('invalid depth')
    prefix = np.zeros(levels[0].shape[:-1], dtype=np.int64)
    for step in range(n):
        k = min(n-step, first if step == 0 and first is not None else horizon)
        if not isinstance(k,int):
            raise ValueError('horizon must be an integer')
        scores = np.asarray(levels[step+k-1])
        if scores.shape != prefix.shape+(4**(step+k),):
            raise ValueError('invalid node layout')
        index = prefix[...,None]*(4**k) + np.arange(4**k)
        local = np.take_along_axis(scores, index, axis=-1)
        if not np.isfinite(local).all():
            raise ValueError('nonfinite score')
        # The winning suffix already determines the rest once the end is visible,
        # except when the first decision alone uses a longer horizon.
        best = local.argmin(-1)
        if step+k == n and (step > 0 or first is None or horizon >= n-1):
            return prefix*4**k + best
        prefix = prefix*4 + best//(4**(k-1))
    return prefix

def strategies(levels):
    if len(levels)==3:
        return {'G':plan(levels,1),'X3':plan(levels,3)}
    if len(levels)!=5:
        raise ValueError('expected 3 or 5 menus')
    return {'G':plan(levels,1),'R3':plan(levels,3),'R4':plan(levels,4),
            'X5':plan(levels,5),'H53':plan(levels,3,first=5)}

def bootstrap(world, deltas, seed, reps=30000):
    """Only complete pairs. delta shape [world,effect], positive means saving.
    Sort by numeric world id and resample entire worlds. Each effect is marginal.
    """
    w=np.asarray(world,dtype=np.int64)
    x=np.asarray(deltas,dtype=np.float64)
    if w.ndim!=1 or x.ndim!=2 or len(w)!=len(x) or len(w)<2 or len(set(w))!=len(w) or not np.isfinite(x).all():
        raise ValueError('invalid paired data')
    x=x[w.argsort()]
    rng=np.random.Generator(np.random.PCG64(seed))
    means=[]
    for i in range(0,reps,512):
        ids=rng.integers(0,len(w),size=(min(512,reps-i),len(w)))
        means.append(x[ids].mean(1))
    limits=np.quantile(np.concatenate(means),[.025,.975,.05/6,1-.05/6],axis=0)
    return np.column_stack((x.mean(0),limits.T))

def history(repo):
    root=Path(repo)/'experiments'
    with np.load(root/'outer-replay-14/results/transfer.npz',allow_pickle=False) as z:
        p=z['pred'].astype(float)
        w=z['world']
        np.testing.assert_array_equal(z['step'][[7,7,6,8]],[3937,3937,3374,4499])
        prev=z['action'][:6,-1]
    with np.load(root/'outer-replay-13b/results/transfer.npz',allow_pickle=False) as z:
        np.testing.assert_array_equal(z['world'],w)
        obs=z['loss'].mean(axis=(1,4))
    if p.shape!=(24,9,2,23,2,84) or obs.shape!=(23,2,64):
        raise ValueError('expected RP14 and RP13B transfer schemas')
    models={'A':p[:6:2,-1,0],'Ae':p[[0,2,4],[7,7,6],0],
            'B':p[1:6:2,-1,0],'C':p[:6:2,-1,1],'D':p[1:6:2,-1,1]}
    acts={}
    hp={}
    for arm,v in models.items():
        a=strategies([v[...,:4],v[...,4:20],v[...,20:]])
        if arm!='Ae':
            j='ABCD'.index(arm)
            np.testing.assert_array_equal(np.stack([a['X3'],a['G']],axis=-1),prev[j%2:6:2,j//2])
        for k,index in a.items():
            acts[arm,k]=index
            hp[arm,k]=np.take_along_axis(obs[None],index[...,None],axis=-1).mean((0,2,3))
    total=np.concatenate(list(acts.values())).reshape(30,46)
    counts=np.array([len(set(x)) for x in total.T])
    print('RP13B historical only. 23 worlds, 46 tasks, 30 decisions/task.')
    print('Unique paths per task: mean, max, total',counts.mean(),counts.max(),counts.sum())
    print('Including four independent uniform paths without replacement, expected union',4+counts.mean()*60/64)
    diffs=np.column_stack([hp['D','G']-hp['D','X3'],hp['Ae','X3']-hp['D','X3'],hp['A','X3']-hp['D','X3']])
    print('Columns: mean, 95% lo/hi, 98.333% lo/hi. PCG64 150003.')
    for name,row in zip(['D G-X3','Ae-D X3','A-D X3'],bootstrap(w,diffs,150003)):
        print(name,row)
    np.testing.assert_allclose(diffs.mean(0),[.509964,-.028,.225543],atol=.00051)

def test():
    import itertools
    rng=np.random.default_rng(15)
    for n in (3,5):
        levels=[rng.integers(0,30,(20,4**d)) for d in range(1,n+1)]
        for k in range(1,n+1):
            for first in [None,n]:
                result=plan(levels,k,first)
                for row in range(20):
                    prefix=()
                    def code(a):
                        return sum(z*4**j for j,z in enumerate(reversed(a)))
                    for i in range(n):
                        d=min(n-i, first if first and not i else k)
                        choice=min(itertools.product(range(4),repeat=d),
                                   key=lambda b:levels[i+d-1][row,code(prefix+b)])
                        prefix+=choice[:1]
                    np.testing.assert_equal(result[row],code(prefix))
        np.testing.assert_array_equal(plan(levels,n),levels[-1].argmin(-1))
        np.testing.assert_array_equal(plan([np.zeros_like(v) for v in levels],n),np.zeros(20))
        if n==5:
            a=strategies(levels)
            np.testing.assert_array_equal(a['X5']//256,a['H53']//256)
            same=a['R3']//256==a['X5']//256
            np.testing.assert_array_equal(a['R3'][same],a['H53'][same])
    print('Reference search checks passed.')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--repo',type=Path,help='Optional read-only RP13B/RP14 history check')
    args=ap.parse_args()
    test()
    if args.repo:
        history(args.repo)
