"""Development-only full one-action support. Wide vs physical combinations from RULES4."""
from real1 import *
import rules4
def unpack(g,z):
    v=[0]*10
    for j,c in enumerate(g.data):v[c[0]]=z>>(8*j)&255
    assert sum(v)==sum(z.to_bytes(16,'little'))
    return tuple(v)
def position(g,s):
    h,b,r,*x=s
    i=g.enemy
    core=(i,x[0],x[1],x[6],x[7],x[12],x[14]if i==4 else x[13],x[16]if i==4 else x[14],x[3],x[4],0)
    return core,unpack(g,h),unpack(g,b),x[18],x[19]
def independent(a,st,k):
    g,h,b,e,d=st;out=Counter()
    if k=='E':
        loss,foes=rules4.end(g,d)
        deals,den=draws(a,g[-1],b)
        for y in foes:
            for hand,left,n in deals:out[y,hand,left,3,0]+=F(n,len(foes)*den)
    else:
        y,hand,t,u,loss=rules4.step(a,g,h,e,d,k)
        if rules4.dead(y):out[None]=F(1)
        elif k[0]=='R':
            rows,den=rules4.extra(a,hand,b,y[-1],7)
            for hh,left,n in rows:out[y,hh,left,t,u]+=F(n,den)
        else:out[y,hand,b,t,u]=F(1)
    assert sum(out.values())==1
    return loss,out
def living(dist):
    # These four encounters have no revival, retargeting to dead slots, or
    # on-death listener. Only compare the new auxiliary projection here.
    out=Counter()
    for key,mass in dist.items():
        if key is not None:
            g,*rest=key
            assert g[0]in (0,4,7,19)
            v=list(g)
            for j in range(2):
                if not g[1+j]:v[3+j]=0
            key=tuple(v),*rest
        out[key]+=mass
    return out
def verify(x,lab,m):
    n=x['n'];a=x['a'];seq=lab(seed=n,init=True,actions=x['tape'])
    g=Game(seq[0]);s=g.init;hp=64
    stats=Counter();log=[];raw_diff=[]
    roots={z['at']:z['root']for z in x['record']['parts']}
    for j,(f,nf)in enumerate(zip(seq[:-1],seq[1:],strict=True)):
        st=position(g,s)
        if j in roots:assert raw(st)==raw(roots[j])
        menu=check.compare(g,s,m,f)
        assert {f['menu'][idx]for idx in menu.values()}==set(rules4.legal(a,st[0],st[1],st[3]))
        for action,idx in menu.items():
            k=f['menu'][idx]
            loss,expected=independent(a,st,k)
            cost,_,_,den,rows=m.step(g,s,action);observed=Counter()
            for weight,y in rows:
                key=position(g,y)if any(y[3:5])else None
                observed[key]+=F(weight,den)
            if observed!=expected:
                raw_diff.append([j,k,[[y,w.numerator,w.denominator]for y,w in observed.items()],[[y,w.numerator,w.denominator]for y,w in expected.items()]])
                stats.update(dead_slot=1)
            assert cost==loss and living(observed)==living(expected),(n,j,k,cost,loss,list((observed-expected).items())[:1],list((expected-observed).items())[:1])
            stats.update(actions=1,successors=len(expected),reveals=int(len(expected)>1),terminal=int(None in expected))
            log.append([j,k,cost,den,len(expected),sha(raw([[y,w.numerator,w.denominator]for y,w in expected.items()]))])
        [action]=[k for k,i in menu.items()if i==nf['index']]
        s,paid,w,d=check.audit_edge(g,s,action,m,hp,nf)
        hp-=paid;stats.update(steps=1)
    assert s is None and 64-hp==x['loss']
    return dict(i=x['i'],a=a,c=stats,evidence=log,raw_diff=raw_diff)
def main():
    lab=Probe('g3');m=Wide('w4');out=[]
    try:
        for j in range(4):
            for x,y in read(M/f'serial/{j:04}.gz')['logs']:out.append(verify(x,lab,m))
    finally:m.close();lab.close()
    print(len(out),sum((r['c']for r in out),Counter()),flush=True)
    put1('qa/bridge.gz',out)
if __name__=='__main__':main()
