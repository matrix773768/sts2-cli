from bridge import *
from metrics import *
RESULT=K/'results'
def restore(g):return (g[0],tuple(g[1]),tuple(g[2]),*g[3:])
def generate(i):
    z=Solver();rows=[];first={};roots_i=[g for g,_ in roots(i)]
    for t in range(1,16):
        summary={}
        for j,g in enumerate(roots_i):
            T=tick(z.p)
            l,u,m,_,_,s=z(int(j==0),t,g)
            if l==u:first.setdefault(ident(g),t)
            d=dict(id=ident(g),t=t,l=l,u=u,m=m,stats=s,**elapsed(T,z.p))
            rows.append(d);summary[ident(g)]=[l,u,m]
        if len(first)==len(roots_i):break
    assert len(first)==len(roots_i)
    print(i,t,len(rows),s[-3],flush=True)
    # Full reconstruction at common first closure. The record contains all reached observations.
    tt=tick(z.p);graph=[];seen=set();opening={}
    def visit(t,g,b):
        k=t,g,b
        if k in seen:return
        seen.add(k);assert t>0
        for h,r,w in draws(b)[0]:
            l,u,m,a,c,_=z(0,t,g,r,h);assert a and l==u and m=='0'
            opts=list(routes(g,h))
            _,p,x,ns=next(v for v in opts if v[0]==a);assert c==p
            graph.append((t,g,b,h,r,a,c,l))
            if b==BASE:
                candidates=[]
                for seq,p,_,n in opts:
                    q,z1,_,act,c0,_=z(0,t,g,r,h,seq);assert act==seq and c0==p
                    assert F(q)>=F(l)
                    candidates.append([seq,p,q,z1])
                opening[ident(g)+'/'+hands(h)]=dict(value=l,pick=a,cost=c,weight=w,options=candidates)
            for nxt in ns:visit(t-1,nxt,r)
    for g in roots_i:visit(t,g,BASE)
    certtime=elapsed(tt,z.p)
    ab=tick(z.p)
    for j,g in enumerate(roots_i):
        l,u,m,_,_,s=z(2 if not j else 0,t,g)
        assert summary[ident(g)]==[l,u,m]
    off=elapsed(ab,z.p);z.close()
    obj=dict(i=i,t=t,first=first,rows=rows,graph=graph,opening=opening,summary=summary,build=certtime,off=off,statsOff=s,lock=hashfile(K/'lock.json'))
    print(i,len(graph),len(opening),put(RESULT/f'proof/{i}.gz',obj)[:12],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1]):generate(i)
