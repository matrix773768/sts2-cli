"""The frozen combinatorial problem. Never import the engine here."""
from itertools import product
from functools import lru_cache
from math import isfinite
from statistics import fmean
from collections import defaultdict
from rp10_reference import evaluate_root,self_test
ARMS=('M999-N','V7','M999-P')
RUNS=(91061,92317,93871)
EPS=.1
NOISE=(.01,.03,.10)
DRAWS=256

@lru_cache(None)
def seq(d):
    return tuple(product(range(4),repeat=d))
def nodes(h=3):
    return tuple(a for d in range(1,h+1) for a in seq(d))
LEAVES=seq(3)
TREE=nodes()

def options(h,p,depth):
    return [p+t for t in seq(min(depth,h-len(p)))]
def winners(scores,group):
    best=min(scores[x] for x in group)
    return [x for x in group if scores[x]==best]

def route(scores,depth,h=3,share=False):
    """Probability mass is split locally at each decision. Keep the request trace."""
    assert depth in range(1,h+1)
    todo=[((),1.)]
    leaves=defaultdict(float)
    trace=[]
    while todo:
        prefix,mass=todo.pop()
        pool=options(h,prefix,depth)
        top=winners(scores,pool)
        take=top if share else top[:1]
        ranking=sorted(scores[x] for x in pool)
        trace.append(dict(before=list(prefix),best=list(top[0]),ties=len(top),
                          count=len(pool),gap=ranking[1]-ranking[0],value=ranking[0]))
        for x in take:
            if len(x)==h:leaves[x]+=mass/len(take)
            else:todo.append((x[:len(prefix)+1],mass/len(take)))
    assert abs(sum(leaves.values())-1)<1e-9
    return dict(leaves),trace
def policy(scores,h=3):
    assert set(scores)==set(nodes(h)) and all(map(isfinite,scores.values()))
    rows={}
    for depth in range(1,h+1):
        dist,trace=route(scores,depth,h)
        path,=dist
        assert sum(t['count'] for t in trace)==4**depth*(h-depth+1)
        rows['D'+str(depth)]=dict(path=list(path),trace=trace)
    return rows

def test10():
    self_test()
    m={a:float(sum(4-i for i in a)) for a in TREE}
    assert all(v['path']==[3,3,3] for v in policy(m).values())
    alt={a:float(-10 if a==(0,2,2) else m[a]) for a in TREE}
    for d in (1,2):
        t=route(alt,d)[1]
        assert t[0]==route(m,d)[1][0]
    assert policy(alt)['D3']['path']==[0,2,2]
    for d in range(1,4):
        wanted=policy(alt)['D'+str(d)]
        use={a:alt[a] for row in wanted['trace'] for a in options(3,tuple(row['before']),d)}
        assert route(use,d)[1]==wanted['trace']
    z={a:0. for a in TREE}
    assert policy(z)['D1']['path']==[0]*3
    z[(2,)]=z[(3,)]=1.
    z[(0,0)]=-1.
    mixed=route(z,1,share=True)[0]
    assert len(mixed)==20 and mixed[(0,0,1)]==1/8 and mixed[(1,2,3)]==1/32
    assert policy(alt)['D1']==policy(dict(alt))['D1']
    return dict(count=len(TREE),paths=len(mixed),logical=[12,32,64],future=True)
