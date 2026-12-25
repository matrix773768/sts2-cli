"""Short unrestricted action audit with exact Fraction arithmetic; no dyadic rounding."""
from bounds import *
from metrics import *
import gc
def tail(g,x):
    need=sum((v+5)//6 for v in g[1])
    incoming=sum(a for j,a in enumerate([4,9 if g[0]==7 else 12,5])if g[1][j])
    turns=0
    for _ in range((need+2)//3):
        a=(10+x)//5+1
        t=a+(14+x+3*a)//5
        turns+=t;x+=3*t
    return incoming*turns
def mix(items):
    a=b=n=0
    for (l,u),w in items:
        a+=w*l;b+=w*u;n+=w
    return F(a,n),F(b,n)
def run(g):
    @cache
    def value(t,g,b,x):
        if t==0:return 0,tail(g,x)
        return mix((act(t,g,h,r,x,3,0),n)for h,r,n in draws(b,x)[0])
    @cache
    def act(t,g,h,b,x,e,d):
        c,dx,ns=finish(g,d)
        l,u=mix((value(t-1,y,b,x+dx),1)for y in ns)
        l+=c;u+=c
        for a in legal(g,h,e):
            if a=='E':continue
            y,j,z,p=hit(g,e,d,a);assert p==0
            if not any(y[1]):return 0,0
            r=remove(h,a)
            if a!='X':lo,hi=act(t,y,r,b,x,j,z)
            else:
                q=b if sum(b)else sub((5,4,1,0,x-1),r)
                def outcomes():
                    for k,v in enumerate(q):
                        if v:
                            m=tuple(int(i==k)for i in range(5))
                            yield act(t,y,add(r,m),sub(q,m),x-1,j,z),v
                lo,hi=mix(outcomes())
            if lo<l:l=lo
            if hi<u:u=hi
        return l,u
    l,u=value(3,g,BASE,0)
    p=Slime();a=p.query(3,reduced(g),mode=1);y=p.query(3,reduced(g),mode=2);p.close()
    assert a[:3]==y[:3]and a[0]<=l*RND<=u*RND<=a[1]
    assert max(l*RND-a[0],a[1]-u*RND)<10
    return dict(id=ident(g),range=[str(l),str(u)],stat=list(act.cache_info()),optimized=a,full=y)
if __name__=='__main__':
    for i,g in enumerate([state(7,[12,33,8]),state(8,[16,29,11],1)]):
        a=run(g);print(a,flush=True);put(K/f'results/checkslime/{i}.json',a);gc.collect()
