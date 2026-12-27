
"""Check each delivered competitor via physical supports and rational valuation."""
from policyread8 import *
def value(u,v,x):
    g,root=subject(v)
    pi={unpack(*r[:4]):r[4:]for r in x['pi']}
    assert root in pi and len(pi)==len(x['pi'])==x['count']
    done={};active=set();edges=Counter()
    def visit(s):
        if terminal(s):return F(),0,0
        if s in done:return done[s]
        assert s not in active
        active.add(s)
        a,lo,hi=pi[s];assert a in u.menu(g,s)
        c,draw,end,d,ys=u.step(g,s,a)
        assert sum(w for w,_ in ys)==d>0
        edges['support']+=len(ys);edges['chance']+=int(len(ys)>1)
        ev=F(c);worst=hops=0
        for w,z in ys:
            assert w>0
            t,maxloss,depth=visit(z)
            ev+=t*w/d;worst=max(worst,maxloss);hops=max(hops,depth)
        active.remove(s)
        assert lo<=ev*x['unit']<=hi
        done[s]=(ev,c+worst,hops+1)
        return done[s]
    ev,worst,hops=visit(root)
    assert len(done)==len(pi)and not active and x['lo']<=ev*x['unit']<=x['hi']
    live=v['path']
    turn=[];s=root
    for i in range(36):
        a=pi[s][0];turn.append(a)
        c,k,end,d,rows=u.step(g,s,a)
        if k or end or len(rows)!=1 or terminal(rows[0][1]):break
        s=rows[0][1]
    if 'price'not in x:
        return dict(i=x['i'],rank=v['rank'],at=v['q'],ev=str(ev),worst=worst,hops=hops,
                    bound=x['lo'],width=str(ev-F(x['lo'],x['unit'])),prefix=turn,live=live,n=len(pi),**edges)
    low=max(F(x['old']),F(x['lo'],x['unit']))
    price=F(x['price']);assert low<=min(ev,price)
    return dict(i=x['i'],rank=v['rank'],at=v['q'],ev=str(ev),worst=worst,hops=hops,
          bound=str(low),width=str(ev-low),actual=str(price),prefix=turn,live=live,n=len(pi),**edges,
          gap_min=str(price-ev),gap_max=str(price-low),reject=bool(price-ev>2))
def run(name):
    preflight()
    data=read(Z/f'proof/{name}.gz');pool=read(Z/'stops/stops21.gz')['stops']
    out=[]
    with worker8(data['tag'])as u:
        for x in data['rows']:
            if x['hi']==INF:continue
            v=pool[x['i']];assert v['id']==x['stop']
            q=value(u,v,x);out.append(q)
            print(q['i'],q['rank'],q['n'],q['live'],q['prefix'],float(F(q['gap_min'])),float(F(q['gap_max'])),q['reject'],flush=True)
    save(f'proof/checked-{name}.gz',dict(source=name,rows=out))
if __name__=='__main__':run(*sys.argv[1:])
