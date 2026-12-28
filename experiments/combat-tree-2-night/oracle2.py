"""Use the frozen OPTIMAL-5 all-actions integer Bellman oracle, on DEV or synthetic states only."""
from bench2 import *
from fractions import Fraction as Fr
from functools import lru_cache
from inspect2 import code
@lru_cache(None)
def kernel():
    base()
    import math5
    return math5
VER='coin16'
@contextmanager
def oracle():
    m=kernel().Machine(VER,OUT)
    assert m.width==163 and pin(m.d/'math.rs')==m.meta['src']
    try:yield m
    finally:
        if m.p.poll()is None:m.close()
def projection(r):
    k=kernel();g=k.Game.__new__(k.Game)
    g.code=r['code'];g.init=tuple(r['state']);g.x=g.init[3:]
    g.enemy,g.ncards,g.strikes=g.code[:3]
    assert len(g.code)==3+6*g.ncards
    g.data=[tuple(g.code[i:i+6])for i in range(3,len(g.code),6)]
    g.tags=[a[:2]for a in g.data];g.hp=[g.x[0]]
    g.razor=False
    g.count=Counter()
    g.n=0
    for i,(c,u)in enumerate(g.tags):
        n=sum((b>>(8*i))&255 for b in g.init[:3]);g.count[c]+=n;g.n+=n
    assert not any(g.x[160:])and g.enemy in [112,104]
    return g
def probe():
    with oracle()as m:
        for k in ['30210','5777']:
            g=projection(oldrows()[k]);print(k,g.n,g.tags,g.units(3,g.init),m.menu(g,g.init))
            for n in [2,3,4,5]:
                v=m.solve(g,g.init,n,limit=3000000,cap=160000)
                save(f'compare/{k}-{n}.json',dict(root=k,n=n,v=v,rules=m.meta['src']))
                print(n,{q:y for q,y in v.items()if q in ['stop','lo','up','act','nodes','proof']})
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
