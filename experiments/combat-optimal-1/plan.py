"""Turn planner, deterministic reconstruction. No seed, hidden deck, or learned input."""
from rules import *
from functools import lru_cache
Z0=2*math.lcm(1,6,126,210,252,462)
U=[Z0**i for i in range(64)]
BIG=10**6*U[-1]
def val(v,t):
    return 'inf'if v>=BIG else str(F(v,U[t]))
def pack(pair,t):return [val(v,t)for v in pair]
def key(r):
    a,c,n=r
    return c,sum(n[0][1])-3*sum(n[0][2])if n else -100,len(a),a
def reduce(g,h,dom=True):
    choices={}
    for a,c,x,n in routes(g,h):
        assert not x
        if n not in choices or c<choices[n][1]:choices[n]=(a,c,n)
    r=sorted(choices.values(),key=key)
    if not dom:return r
    if not r[0][2]and not r[0][1]:return r[:1]
    if g[0]<=4:
        keep=[]
        for a,c,n in r:
            if not n:return [(a,c,n)]
            hp=n[0][1];v=n[0][2]
            if not any(m[0][1]<=hp and m[0][2]>=v for _,_,m in keep):
                keep.append((a,c,n))
        return keep
    return r
class Plan:
    def __init__(self,dom=True):
        self.dom=dom
        self.pre=cache(self._pre)
        self.branch=cache(self._branch)
        self.menu=lru_cache(maxsize=75000)(lambda g,h:reduce(g,h,dom))
        self.tried=self.deals=self.skips=0
    def _branch(self,t,n,b):
        if not n:return 0,0
        if not t:return 0,BIG
        if len(n)==1:return self.pre(t,n[0],b)
        a,c=self.pre(t,n[0],b);k,d=self.pre(t,n[1],b)
        assert not ((a+k)%2)and (max(c,d)>=BIG or not (c+d)%2)
        return (a+k)//2,BIG if max(c,d)>=BIG else (c+d)//2
    def query(self,t,n,b,c):
        a,d=self.branch(t-1,n,b)
        return a+c*U[t-1],min(BIG,d+c*U[t-1])
    def pick(self,t,g,h,b):
        lo=hi=BIG;best=None
        for a,c,n in self.menu(g,h):
            if self.dom and c*U[t-1]>=hi:self.skips+=1;break
            self.tried+=1
            l,u=self.query(t,n,b,c)
            if l<lo:lo=l
            if u<hi:hi=u;best=(a,c,n)
        return lo,hi,best
    def _pre(self,t,g,b):
        opts,den=draws(b)
        f=Z0//den
        assert f*den==Z0
        lo=hi=0;self.deals+=len(opts)
        for h,rem,p in opts:
            a,c,_=self.pick(t,g,h,rem)
            lo+=a*p;hi+=c*p
        return lo*f,min(BIG,hi*f)
    def stats(self):
        return dict(pre=list(self.pre.cache_info()),branch=list(self.branch.cache_info()),menu=list(self.menu.cache_info()),tried=self.tried,deals=self.deals,skips=self.skips)
def pilot(i,depth,dom=True):
    import gc
    results=[]
    for t in depth:
        st=time.perf_counter();cpu=time.process_time()
        p=Plan(dom);a={};ok=True
        for g,_ in roots(i):
            l,u=p.pre(t,g,BASE)
            a[ident(g)]=pack([l,u],t);ok&=l==u
        end=time.perf_counter()-st
        print(i,t,round(end,4),list(a.values())[0],p.stats(),ok,flush=True)
        results.append(dict(roots=a,t=t,wall=end,cpu=time.process_time()-cpu,**p.stats()))
        del p;gc.collect()
        if ok:break
    return results
if __name__=='__main__':
    for i in sys.argv[2]:
        put(K/'pilot'/sys.argv[1]/(i+'.json'),pilot(int(i),map(int,sys.argv[3].split(',')),len(sys.argv)<5))
