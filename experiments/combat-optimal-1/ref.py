"""Independent exhaustive action recursion on real hands, and small adversarial checks."""
from rules import *
INF=10**100
def best(edges):
    return tuple(map(min,zip(*edges)))
def mean(rows,n):
    lo=hi=p=0
    for (a,b),w in rows:
        lo+=a*w;hi+=b*w;p+=w
    assert n==p and n>0
    return lo/n,hi/n if hi<INF else INF
def shift(v,p):return v[0]+p,min(INF,v[1]+p)
def exact(a,b):
    assert a==b and b<INF
    return a
def mini():
    def case(p,t):
        if t==1:return (0,INF)
        return best([(2,2),mean([((0,0),1),((p,p if t==3 else INF),1)],2)])
    for p,y in [(3,1.5),(6,2)]:
        assert case(p,1)==(0,INF) and case(p,2)==(y,2)and case(p,3)==(y,y)
    a,w=draws(BASE);assert w==462 and len(a)==19
    assert sum(len(draws(b)[0])for _,b,_ in a)==54 and sum(n*draws(b)[1]for _,b,n in a)==2772
    # S1: fixed 6 HP, incoming 6. S ends, D only costs 1 and S kills next turn.
    for h,l in [((1,0,0,0,0),0),((0,1,0,0,0),1)]:
        v=list(routes(state(0,[6]),h))
        assert sorted((a,c)for a,c,x,n in v)==[(('D','E'),1),(('E',),6)]if l else v==[(('E',),6,0,(state(0,[6],1),)),(('S0',),0,0,())]
    ref=Reference()
    assert exact(*ref.pre(2,state(0,[6]),BASE))==0 # no attack only DDDD+C blocks then guaranteed attack
    return ref.stats()
class Reference:
    def __init__(self):
        self.pre=cache(self._pre);self.play=cache(self._play);self.branches=self.edges=0
    def _pre(self,t,g,b):
        if t==0:return F(0),INF
        r,n=draws(b);self.branches+=len(r)
        return mean(((self.play(t,g,h,a,3,0),w)for h,a,w in r),n)
    def _play(self,t,g,h,b,e,d):
        out=[]
        for a in legal(g,h,e):
            self.edges+=1
            if a=='E':
                z,x,ns=finish(g,d);assert not x
                y=mean(((self.pre(t-1,f,b),1)for f in ns),len(ns))
            else:
                f,j,k,z=hit(g,e,d,a)
                y=self.play(t,f,remove(h,a),b,j,k)if any(f[1])else (F(0),F(0))
            out.append(shift(y,z))
        return best(out)
    def stats(self):
        return dict(pre=list(self.pre.cache_info()),play=list(self.play.cache_info()),branches=self.branches,edges=self.edges)
def baseline(t):
    ref=Reference();s=time.perf_counter();cpu=time.process_time()
    val=ref.pre(t,state(0,[58]),BASE)
    r=dict(v=list(map(str,val)),wall=time.perf_counter()-s,cpu=time.process_time()-cpu,**ref.stats())
    print(r,flush=True);return r
if __name__=='__main__':
    print(mini(),flush=True)
    for a in sys.argv[1:]:put(K/f'pilot/base{a}.json',baseline(int(a)))
