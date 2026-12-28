"""Optional capability patches. No order materialized for unrelated rooms."""
from hardships import *
import market,visitors
NAMES=['Wound','Beckon','DualWield']+visitors.CARDS+['Afterlife']
def line(g,b):
    cards=[g.slot(c)for c in b['hand']if c['card_type']in ('Power','Attack')]
    assert all(0<=k<16 for k in cards)
    seq=sum(k<<(j*4)for j,k in enumerate(cards))
    return (*seq.to_bytes(5,'little'),len(cards)+1)
def check(g,s,b):
    if getattr(g,'ordered',False):
        expected=line(g,b)
        assert tuple(s[381:387])==expected,(s[381:387],expected)
    return visitors.verify(g,s,b)
@lru_cache(None)
def install():
    w=market.install()
    w.CODES.update(enumerate(NAMES,212))
    w.bind8()
    project=w.project8
    advance=w.edge8
    def strict(g,s,b):
        return project(g,s,check(g,s,b))
    def cheap(g,s,a,u,hp,nf):
        if getattr(g,'ordered',False) and a==0 and 'board' in nf and not s[27]:
            b=nf['board']
            hand=g.bin(b['hand']);pile=g.bin(b['top'])+sum(n*g.bit(c)for c,n in b['bag']);discard=g.bin(b['discard'])
            got=u.call(g,'observed',s,a,hand,pile,discard)
            if got!=['full']:
                cost,d,n,*parts=map(int,got);stride=388
                assert len(parts)==n*stride and 0<sum(parts[::stride])<=d
                assert b['hp']>0 and sum(max(0,x-y)for x,y in nf['paid'])==cost
                rows=[]
                for i in range(0,len(parts),stride):
                    wt=parts[i];z=tuple(parts[i+1:i+stride])
                    try:strict(g,z,b)
                    except AssertionError:continue
                    rows.append((z,cost,wt,d))
                assert len(rows)==1,(n,len(rows),line(g,b))
                return rows[0]
        return advance(g,s,a,u,hp,nf)
    w.project8=w.check.project=w.wire7.project7=strict
    w.edge8=cheap
    return w
def binding(f):
    w=install()
    b=f['board']
    g=w.Game8(f)
    visitors.gate(g,f)
    if g.count[214]:
        assert not getattr(g,'visitor',False)
        assert not(g.gen or g.pp or g.razor or g.sale or g.variants or g.marks),'ordered instance flag'
        assert not any(g.count[j]for j in [17,40,42,49,51,76,94,95,98,99,123,125,126,135]),'copy/reset'
        assert not set(g.original_pots)&{'BlessingOfTheForge','LiquidMemories','Duplicator','DistilledChaos'}
        assert not set(g.rel)&{'GamblingChip','BottleOfLightning','GremlinHorn'},'ordered listener'
        for c in w.math5.keys(b):
            i=g.slot(c);k=g.data[i][0]
            assert (c['card_type']in ('Power','Attack'))==(g.data[i][3]>0 or k in (8,37,49,54,65,78,87,88,89,90,91,100,101,102,118,123,124,125,126,134,135,169)),c['kind']
        g.ordered=True
        g.x[378:384]=line(g,b)
    return g
