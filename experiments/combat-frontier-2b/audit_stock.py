"""Check whether the optimal actions in the two matched adverse cases are tied."""
from audit_opening import *
def compare(a):
    safe()
    hp='42.48'
    g,=[g for g in op.roots(19)if g[1:3]==(42,48)]
    hset,n=op.draws(a,g[-1],op.deck(a))
    h,b,w=next(v for v in hset if op.hand(v[0])=='SSDDC')
    truth=next(r for r in rows(LAB/f'initial-{a}.csv')if r['hp']==hp and r['hand']=='SSDDC')
    depth=schedule()[1][a]['t']
    tag='k'+str(op.width(a,depth))
    assert digest(location(tag))==read(OLD/'LOCK-CACHE.json')['sha256'][location(tag).relative_to(R.parent).as_posix()]
    with closing(Packed(tag))as sub:
        minimum,high,_,top,_,_,menu,_=sub.call(1,a,depth,g,b,h,3,0,True)
        assert minimum==high==truth['opt']and peak(sub.p)<5.5e9
    records=[]
    for word,(fee,lo,hi)in sorted(menu.items()):
        z,_,_,l=op.boundary(a,g,h,b,3,0,word)
        assert fee==z and l==len(word)
        records.append(dict(a=a,hp=hp,hand=op.hand(h),bag=op.hand(b),p=str(F(w,n)),action=op.show(word),cost=fee,
             future=float(F(lo)-fee),gap=float(F(lo)-F(minimum)),total=lo,upper=hi))
    print(a,len(records),sum(x['total']!=x['upper']for x in records),flush=True)
    return records
if __name__=='__main__':save(DOC/'OPENING-STOCK.csv',compare(6)+compare(27))
