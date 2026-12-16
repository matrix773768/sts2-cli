"""CPU-only NumPy checks. No production, writes, downloads or dispatch.
T is the count of distinct one-enemy training menus per wide arm.
Use measured time and incremental allocation for all other costs.
"""
import argparse
import numpy as np
# T, validation menus (one enemy), held worlds, second (three-menu) worlds, K4 diagnostic
tiers=[('XL',20000,640,256,24,True),('L',12000,400,192,16,True),
       ('M',8000,320,128,0,True),('S',4000,160,96,0,False),
       ('XS',1600,80,64,0,False),('pilot',400,40,24,0,False)]

def loss(error):
    """Input normalized residuals (...,4) per menu. First 3 are actual cards."""
    v=np.asarray(error,dtype=float)
    assert v.shape[-1]==4 and np.isfinite(v).all()
    a=(v**2).mean(-1)
    c=v[...,:3]
    r=((c-c.mean(-1,keepdims=True))**2).mean(-1)
    return a,r

def choose(pred):
    """Expected HP loss in original units, axes: world, seed, enemy, action."""
    assert pred.ndim==4 and pred.shape[2:]==(2,4) and np.isfinite(pred).all()
    return pred.mean(2).argmin(-1)

def score(pred,observed):
    # Fully observed one-window panel only. Group multiple windows per world outside.
    # observed: world, enemy, fold, key, action.
    assert observed.ndim==5 and observed.shape[1:3]==(2,2) and observed.shape[-1]==4
    assert len(observed)==len(pred) and np.isfinite(observed).all()
    idx=choose(pred)
    return np.take_along_axis(observed.mean((1,3)),idx[:,None,:],axis=2).mean(-1)

def test():
    rng=np.random.default_rng(120012)
    e=rng.normal(size=(30,4))
    a,r=loss(e)
    assert np.allclose(r,sum((e[:,i]-e[:,j])**2 for i,j in [(0,1),(1,2),(0,2)])/9)
    x=e.copy()
    x[:,3]+=100
    assert np.allclose(r,loss(x)[1])
    p=rng.normal(size=(7,3,2,4))
    y=rng.normal(size=(7,2,2,8,4))
    ans=score(p,y)
    for w in range(7):
        for f in range(2):
            vals=[]
            for s in range(3):
                i=min(range(4),key=lambda i:p[w,s,:,i].sum())
                vals.append(y[w,:,f,:,i].mean())
            assert np.isclose(ans[w,f],np.mean(vals))
    assert (choose(np.zeros_like(p))==0).all()
    print('Three-card loss and shared-choice tests passed.')

def rows():
    for name,t,d,h,z,k4 in tiers:
        # Mixed and Natural share half. K4 adds 3 more keys for 1/4 of Mixed.
        train=6*t+(3*t if k4 else 0)
        dev=4*4*d
        held=h*2*2*4*2*8
        triple=z*2*64*2*8
        yield (name,t,d,h,z,train,dev,held,triple,train+dev+held+triple)

if __name__=='__main__':
    if not __debug__:raise ValueError('Do not disable assertions')
    a=argparse.ArgumentParser()
    a.add_argument('--rate',type=float,default=16,help='observed condition FULL/s')
    a.add_argument('--kb',type=float,default=50,help='allocated decimal kB per condition FULL')
    args=a.parse_args()
    assert args.rate>0 and args.kb>0
    test()
    print('tier T dev held triples train_LABELS dev_LABELS held_LABELS triple_LABELS total minutes GB')
    for row in rows():
        print(*row,round(row[-1]/args.rate/60,1),round(row[-1]*args.kb/1e6,3))
    print('Condition battles only. Excludes pilots, source runs, H, training, preflight, temporary files and sealing.')
