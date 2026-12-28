"""17 printed types, Bane tracked explicitly and a recyclable slot after Offering."""
from dock2 import *
from functools import lru_cache
import copy
@lru_cache(1)
def install_slot():
    w=projector();w.bind8()
    other=w.wire7.view7
    class Separate(w.Game8):
        def bit(self,c):
            if c['kind']=='AscendersBane':return 0
            return super().bit(c)
    def visible(g,s):
        if not getattr(g,'lease',False) or s[27]==18 or not s[139]:return other(g,s)
        assert 65<=s[139]<=82 and not s[140]
        pool=w.wire7.powers7();name=list(pool)[s[139]-65];c=pool[name]
        b=copy.copy(g);b.data=g.data.copy();b.tags=g.tags.copy();b.names=g.names.copy()
        b.count=g.count.copy();b.count[c[0]]+=1;b.overflow=False
        if c not in g.data:
            assert g.data[15][:2]==(82,1)
            b.tags[15]=c[:2];b.names[15]=name;b.data[15]=c
        return b
    w.view7=w.wire7.view7=visible
    return Separate
def special(f):
    cls=install_slot();b=f['board'];kind='AscendersBane'
    assert b['potions']==['PowerPotion'] and sum(c['kind']==kind for c in f['deck'])==1
    hand=[c for c in b['hand']if c['kind']!=kind]
    bag=[v for v in b['bag']if v[0]['kind']!=kind]
    assert len(hand)+len(bag)+1==len(b['hand'])+len(b['bag'])
    shadow=dict(f,deck=[c for c in f['deck']if c['kind']!=kind],board=dict(b,hand=hand,bag=bag,potions=['SkillPotion']))
    g=cls(shadow)
    assert g.enemy==201 and len(f['deck'])==21 and len(g.tags)==16
    assert [k for k,up in g.tags]==[0,0,1,1,2,4,6,11,12,13,15,29,30,37,47,82] and g.tags[-1]==(82,1)
    assert not(g.gen or g.pp or g.variants or g.marks or g.sale or g.razor or g.touch or g.tangled)
    assert set(g.rel)<={'BurningBlood','NewLeaf','WarPaint','BookOfFiveRings','AmethystAubergine'}
    assert not any(g.x[381:]) and g.x[26]==51
    g.x[26]=29;g.x[383]=245;g.x[381]=1+int(len(hand)<len(b['hand']))
    g.pp=g.restricted=g.separate=g.lease=True;g.original_pots=('PowerPotion',);g.views={}
    g.init=(*g.init[:3],*g.x);g.start=(*g.start[:3],*g.x)
    return g
def admit(f):
    from hardships import begin
    return begin(f,special)
def check():
    with observe('v37') as u:
        f=fresh()['21_7']['frame']|get('across/21_7-Tree.gz')['facts']
        g=admit(f);s=g.init
        print(g.names,env().compare8(g,s,u,f),u.call(g,'compress',s,82))
def run(dst='lease'):
    suite({'Leaf':land(3,0,0),'Tree':land(3),'Power':land(8),'Long':land(8,108000,7)},'v37',dst,['21_7'],entry=admit)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
