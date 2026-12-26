"""Rule-only fork test. Take one accessible public prefix per newly opened entry."""
from lock6 import *
def reach(u,g,s):
    moves=u.menu(g,s)
    return next((a for a in moves if isdrink(s,a)or 1<=a<=64 and g.data[(a-1)//4][0]==76),None)
def trial(u,g):
    s=g.init;act=reach(u,g,s);prefix=[]
    for _ in range(3):
        if act:break
        _,_,_,d,t=u.step(g,s,0)
        w,s=next(((w,y)for w,y in t if reach(u,g,y)),t[0])
        act=reach(u,g,s);prefix.append([w,d,sha(raw(list(map(str,s))))])
    assert act
    before=tuple(s)
    q,_=u.plan(g,s,1)
    results={}
    if isdrink(s,act):
        # A cyclic family covers all three positions. Check all three + skip.
        discard=set()
        for j in range(33):
            ids=[1+(j+i)%33 for i in range(3)]
            rank,d,*state=map(int,u.call(g,'offer',s,act,*ids))
            assert d==32736 and u.menu(g,state)==[98,99,100,101]
            for i in [3,2,1,0]:
                fee,_,_,den,[(w,t)]=u.step(g,state,98+i)
                assert w==den==1 and not fee
                if i==3:discard.add(t)
                else:assert results.setdefault(ids[i],t)==t
        assert len(discard)==1
    else:
        _,_,_,d,rows=u.step(g,s,act);assert len(rows)==d==33
        for w,t in rows:
            assert w==1
            results[t[139]]=t
    assert sorted(results)==list(range(1,34))and s==before
    arms=[]
    for i,t in sorted(results.items()):
        assert t[139]==i and t[27]!=18
        opts=u.menu(g,t)
        p,_=u.plan(g,t,1)
        assert p['path'][0]in opts
        arms.append([i,sha(raw(list(map(str,t)))),len(opts),p['path'],p['edges'],p['truncated']])
    repeat,_=u.plan(g,s,1)
    assert (repeat['value'],repeat['path'],repeat['edges'])==(q['value'],q['path'],q['edges'])
    return dict(prefix=prefix,action=act,arms=arms)
if __name__=='__main__':
    locked()
    rows=[r for r,z in zip(parent6(),read(Z/'scan.gz'),strict=True)if z['scope']=='target'and not z['blocks']]
    data=actual(rows);out=[]
    for r in rows:
        with worker('b1')as u:
            k=r['rank'];g=Game6(data[r['entry']]['f'])
            try:v=trial(u,g)
            except Exception:
                v=dict(error=traceback.format_exc()[-800:]);print(k,v['error'][-110:])
            out.append(dict(rank=k,**v))
            if len(out)%20==0:print(len(out))
            if u.p.poll()!=None:continue
    save('breadth2.gz',out)
