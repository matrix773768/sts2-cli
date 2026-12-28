"""Wound is a pile type. A single public Bane occupies one of four locations."""
from crossgift import *
def gate53(f):
    ready53();w=register()
    g=w.Game8(f);b=f['board']
    assert g.enemy==205 and g.count[3]==g.count[51]==g.count[19]==1
    assert set(g.rel)<={'BurningBlood','PreciseScissors','Gorget','TheCourier','RegalPillow'}
    assert b['potions']==['GamblersBrew']and g.x[26]==44 and not g.x[104]
    assert len(g.tags)==16 and not(g.gen or g.razor or g.touch or g.variants or g.pp or g.marks)and g.sale
    assert {k for k,_ in g.tags}=={0,1,2,3,5,6,11,17,19,31,51,56,52,225,226}
    assert g.tags.index((3,0))==4 and not any(g.x[377:])
    h,d,r=g.init[:3]
    bit=1<<(8*4)
    assert (h+d)&(255*bit)==bit and r==0
    if h&bit:g.x[381]=2;h-=bit
    else:g.x[381]=1;d-=bit
    g.x[378]=dict(b['enemies'][0]['powers'])['Slippery']
    if len(w.math5.KINDS)==212:w.math5.KINDS+=['Wound','Beckon']
    assert w.math5.KINDS[212]=='Wound'
    g.tags[4]=(212,0);g.names[4]='Wound';g.data[4]=(212,0,0,0,0,0)
    g.code=[g.enemy,16,g.strikes,*sum((list(w.wire7.canon(v))for v in g.data),[])]
    # The native observer decodes the extra token into zero mass in the packed piles.
    g.data.append((3,0,0,0,0,0));g.names.append('AscendersBane');g.tags.append((3,0))
    other=g.bit;g.bit=lambda c:0 if c['kind']=='AscendersBane'else other(c)
    g.maxhp=b['max_hp']
    assert 0<b['hp']<=g.maxhp<=120
    g.x[377]=205;g.x[120:122]=[b['hp'],g.maxhp];g.bay=True
    g.init=(h,d,r,*g.x)
    return g
@lru_cache(1)
def ready53():
    ready51();w=register()
    prev=w.project8;old=w.compare8
    def view(g,s,b):
        if not getattr(g,'bay',False):return prev(g,s,b)
        has=lambda seq:sum(c['kind']=='AscendersBane'for c in seq)
        count=sum(n for c,n in b['bag']if c['kind']=='AscendersBane')+has(b['top'])
        h,e,d=map(has,[b['hand'],b['exhaust'],b['discard']])
        if s[27]==19:
            choice=b['choice'];moved=has(choice['options'][k][2]for k in choice['picked'])
            h-=moved;d+=moved
        assert count+h+e+d==1 and min(count,h,e,d)>=0
        assert s[384]==count+h*2+e*3+d*4 and not s[107]
        return prev(g,s,b)
    def compare(g,s,u,f):
        if not getattr(g,'bay',False)or not s[27]:return old(g,s,u,f)
        b=f['board'];view(g,s,b)
        assert s[27]in (9,19)
        v={}
        for i,name in enumerate(f['detail']):
            assert name.startswith('CombatResolveChoice')
            if 'None'in name:v[81]=i;continue
            j=int(re.search(r'\d+',name).group());card=b['choice']['options'][j][2]
            v.setdefault(121 if card['kind']=='AscendersBane'else 65+g.slot(card),i)
        assert sorted(v)==u.menu(g,s),(sorted(v),u.menu(g,s),s[384])
        return v
    w.project8=w.check.project=w.wire7.project7=view
    w.compare8=compare
def run(tag='v50',dst='extra53',arms='Leaf Tree Rotate Long'):
    ready53()
    rerun(tag,dst,['33_8'],gate53,arms,script='bay')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
