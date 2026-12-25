"""Run from the ZIP or this repository. Never opens the native log tree."""
from reader import Lower,physical,mini,negative
from plan import *
import gc
def cold(n):
    t=time.perf_counter();f=list(csv.DictReader((D/'ROOTS.csv').open(encoding='utf8')))
    base={v['root']:v for v in f}
    hands1={(v['root'],v['hand']):v for v in csv.DictReader((D/'OPENING.csv').open(encoding='utf8'))}
    assert len(base)==725 and len(hands1)==13775
    mini();assert negative()==5
    for i in range(n):
        p=Plan();z=Lower();xx=F(0);num=0
        @cache
        def verify(t,g,b):
            nonlocal num
            assert t>0
            tot=F(0);k=0
            for (h,r),w in physical(b).items():
                l,u,act=p.pick(t,g,h,r)
                assert l==u
                a,c,ns=act
                assert (a,c,0,ns)in list(routes(g,h))
                future=sum((verify(t-1,f,r)for f in ns),F(0))/len(ns)if ns else 0
                assert F(l,U[t-1])==c+future
                if b==BASE:
                    v=hands1[ident(g),hands(h)]
                    assert F(v['L'])==F(v['U'])==c+future
                    assert ' '.join(a) in v['proven'].split(' | ')
                tot+=w*(c+future);k+=w;num+=1
            return tot/k
        for g,weight in roots(i):
            row=base[ident(g)];v=F(row['L']);a=int(row['t'])
            assert row['status']=='EXACT'and F(row['weight'])==weight
            assert p.pre(a,g,BASE)==(v*U[a],v*U[a])
            assert verify(a,g,BASE)==v==F(z.pre(a,g,BASE),z.U[a])
            xx+=weight*v
        print(IDS[i],xx,round(float(xx),9),num,'verified observations',flush=True)
        verify.cache_clear();del z,p;gc.collect()
    print(round(time.perf_counter()-t,3),'seconds')
if __name__=='__main__':cold(7 if '--all'in sys.argv else 1)
