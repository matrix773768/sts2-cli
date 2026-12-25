"""Reader. Shares rules.py (primitive player and monster effects), no Rust or optimizer import."""
from ref import Reference,mini,exact
from rules import *
from metrics import *
import gc
@cache
def physical(b):
    # Build the physical refill from the permanent pool, excluding cards already dealt.
    prev=sum(b)
    if prev<5:
        fixed=b;cards=[j for j in range(3)for _ in range(BASE[j]-b[j])]
    else:
        fixed=Z;cards=[j for j in range(4)for _ in range(b[j])]
    r=Counter()
    for event in combinations(range(len(cards)),5-sum(fixed)):
        a=list(fixed);y=[0]*5
        for k,j in enumerate(cards):
            if k in event:a[j]+=1
            else:y[j]+=1
        r[tuple(a),tuple(y)]+=1
    assert r and len(r)==len(draws(b)[0])and sum(r.values())==draws(b)[1]
    assert r=={(h,u):p for h,u,p in draws(b)[0]}
    return r
def eq(v):assert v[0]==v[1]!='inf'and v[2]=='0';return F(v[0])
def validate_menu(menu,g,h):
    assert [(list(a),p)for a,p,x,n in routes(g,h)]==[(a,p)for a,p,*_ in menu]
def shuffle_check(b,r):assert physical(b)==r
def common(arms):
    a,=set(arms);return a
def negative():
    g=state(0,(58,));h=(3,2,0,0,0)
    v=[(list(a),c)for a,c,x,n in routes(g,h)]
    r=physical(BASE).copy();r.popitem()
    bad=[(shuffle_check,(BASE,r)),(common,(['D','S0'],)),(validate_menu,([x for x in v if x[1]!=0],g,h)),(eq,(['3/2','2','0'],)),(shuffle_check,((1,0,0,0,0),physical(Z)))]
    for f,args in bad:
        try:f(*args)
        except (ValueError,AssertionError):continue
        raise AssertionError(f)
    return len(bad)
# Different variable scaling, no dominance or branch and bound. Index terminals by hand requirements.
class Lower:
    def __init__(self):
        self.expand=cache(self._expand);self.pre=cache(self._pre)
        self.actions=self.obs=0;self.U=[(19*27720)**n for n in range(18)]
    def _expand(self,g):
        req={}
        for a,p,x,n in routes(g,(3,3,1,0,0)):
            c=Counter(k[0]for k in a)
            req[(c['S'],c['D'],c['B'],p,n)]=True
            self.actions+=1
        return list(req)
    def _pre(self,t,g,b):
        if not t:return 0
        v=0;den=0
        opts=self.expand(g)
        for (h,r),weight in physical(b).items():
            self.obs+=1;den+=weight
            m=None
            for s,d,a,p,n in opts:
                if h[0]<s or h[1]<d or h[2]<a:continue
                val=p*self.U[t-1]
                if n:
                    if len(n)==1:val+=self.pre(t-1,n[0],r)
                    else:
                        q=self.pre(t-1,n[0],r)+self.pre(t-1,n[1],r);assert q%2==0;val+=q//2
                if m is None or val<m:m=val
            v+=weight*m
        assert (v*self.U[1])%den==0
        return v*self.U[1]//den
def proof(i):
    start=tick();f=K/f'results/proof/{i}.gz';doc=read(f)
    assert doc['i']==i and doc['lock']==hashfile(K/'lock.json')
    graph={};used=set();ch=Counter()
    for t,g,b,h,r,a,c,l in doc['graph']:
        g=(g[0],tuple(g[1]),tuple(g[2]),*g[3:])
        k=t,g,tuple(b),tuple(h),tuple(r)
        assert k not in graph
        graph[k]=tuple(a),c,F(l)
    @cache
    def replay(t,g,b):
        assert t>0
        den=0;value=0
        for (h,r),p in physical(b).items():
            k=t,g,b,h,r;used.add(k);seq,c,l=graph[k];assert seq
            y=g;d=cost=0;e=3;ns=None
            for j,a in enumerate(seq):
                assert a in list(legal(y,h,e))and ns is None
                ch[a]+=1
                if a=='E':
                    pay,_,ns=finish(y,d)
                else:
                    y,e,d,pay=hit(y,e,d,a);h=remove(h,a)
                    if not any(y[1]):ns=()
                cost+=pay
            assert ns is not None and cost==c
            future=sum((replay(t-1,z,r)for z in ns),F(0))/len(ns)if ns else 0
            assert l==c+future
            value+=p*l;den+=p
        return value/den
    z=Lower();expect=0
    for g,p in roots(i):
        k=ident(g);t=doc['t']
        l=eq(doc['summary'][k]);expect+=p*l
        assert replay(t,g,BASE)==l
        assert F(z.pre(t,g,BASE),z.U[t])==l
        if i==0:
            a=Reference()
            assert exact(*a.pre(t,g,BASE))==l
        for (h,r),w in physical(BASE).items():
            v=doc['opening'][k+'/'+hands(h)]
            assert v['weight']==w
            validate_menu(v['options'],g,h)
            assert F(v['value'])==graph[t,g,BASE,h,r][2]
            for (a,c,_,n),(seq,pay,lo,hi) in zip(routes(g,h),v['options'],strict=True):
                assert F(lo)==c+(sum((F(z.pre(t-1,d,r),z.U[t-1])for d in n),F(0))/len(n)if n else 0)
                assert F(lo)>=F(v['value'])
                if seq==v['pick']:assert lo==hi==v['value']
    assert len(used)==len(graph)
    ret=dict(i=i,proof=hashfile(f),actions=ch,lowEdges=z.actions,lowCache=list(z.pre.cache_info()),obs=z.obs,graph=len(graph),value=str(expect),**elapsed(start))
    print(i,ret['value'],ret['graph'],ret['lowCache'][1],ret['wall']/1e9,flush=True)
    return ret
if __name__=='__main__':
    a=mini();b=negative()
    for i in map(int,sys.argv[1]):
        u=proof(i);put(K/f'results/reader/{i}.json',dict(positive=a,rejected=b,**u));gc.collect()
