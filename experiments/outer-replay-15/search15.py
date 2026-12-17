"""Score-only rolling search. No experiment imports or outcome access."""
import numpy as np
from itertools import product
DEPTHS={3:dict(G=(1,1,1),X3=(3,2,1)),5:dict(G=(1,1,1,1,1),R3=(3,3,3,2,1),
        R4=(4,4,3,2,1),X5=(5,4,3,2,1),H53=(5,3,3,2,1))}
COST={3:dict(G=12,X3=64),5:dict(G=20,R3=192,R4=512,X5=1024,H53=1152)}
SEEDS=(91061,92317,93871)
MODELS={3:('A','Ae','B','C','D'),5:('D',)}
def decode(i,n):
    assert 0<=i<4**n
    return [int(i//4**j%4) for j in reversed(range(n))]
def encode(path):
    i=0
    for x in path:
        assert 0<=x<4
        i=i*4+x
    return i
def levels(n):
    i=0
    for k in range(1,n+1):
        yield slice(i,i+4**k)
        i+=4**k
def plan(n,method,evaluate):
    path=[];nodes=0
    schedule=DEPTHS[n][method]
    for j,k in enumerate(schedule):
        z=evaluate(tuple(path),k)
        nodes+=len(z)
        assert z.shape==(4**k,) and np.isfinite(z).all()
        winner=decode(int(z.argmin()),k)
        if j+k==n and schedule[j:]==tuple(range(k,0,-1)):
            path+=winner
            break
        path.append(winner[0])
    assert len(path)==n and nodes==COST[n][method]
    return encode(path)
def select(n,scores):
    # Last axis consists of breadth-first layers, excluding the root.
    lv=[scores[...,i] for i in levels(n)]
    assert scores.shape[-1]==sum(x.shape[-1] for x in lv)
    out=np.empty((*scores.shape[:-1],len(DEPTHS[n])),dtype='<i2')
    for row in np.ndindex(scores.shape[:-1]):
        def cached(path,k):
            a=encode(path)*4**k
            return lv[len(path)+k-1][row][a:a+4**k]
        for j,method in enumerate(DEPTHS[n]):out[row+(j,)]=plan(n,method,cached)
    if n==5:
        g,r,s,x,h=np.moveaxis(out,-1,0)
        assert (x//256==h//256).all()
        assert ((x//256!=r//256)|(h==r)).all()
        assert (np.take_along_axis(lv[-1],r[...,None],-1)[...,0]>=lv[-1].min(-1)).all()
    return out
def masks(n):
    return {'pred':['model','init','enemy','node'],'path':['model','init','enemy','method'],
            'loss':['world','enemy','fold','path','key'],'dead':['world','enemy','fold','path','key'],
            'world_delta':['world','init','enemy','fold'],'models':MODELS[n],'seeds':SEEDS,
            'methods':list(DEPTHS[n]),'horizons':DEPTHS[n],'depth':n}
def test():
    from reference.depth15 import strategies
    rng=np.random.default_rng(919)
    for n in [3,5]:
        for scale in (1,5,500):
            z=rng.integers(0,scale,(3,2,sum(4**i for i in range(1,n+1))))
            expect=strategies([z[...,i] for i in levels(n)])
            assert np.array_equal(select(n,z),np.stack([expect[k] for k in DEPTHS[n]],-1))
            for h,method in enumerate(DEPTHS[n]):
                a=select(n,z)[...,h]//4**(n-1)
                d=DEPTHS[n][method][0]
                hidden=z.copy()
                for j,sl in enumerate(levels(n),1):
                    if j>d:hidden[...,sl]=hidden[...,sl][...,::-1]
                assert np.array_equal(a,select(n,hidden)[...,h]//4**(n-1))
        assert all(decode(i,n)==list(t) and encode(t)==i for i,t in enumerate(product(range(4),repeat=n)))
    print('OK depths, ties, first-step visibility, node count and numbering')
if __name__=='__main__':test()
