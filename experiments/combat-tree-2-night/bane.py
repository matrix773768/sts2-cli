"""At 16 recipes plus a status, unplayable ethereal Bane has its own zone."""
from crest import *
def engine(files,local):
    files['aqua.rs']=patch(files['aqua.rs'],'let total=size(s.b);','let total=size(s.b)+u8::from(onboard(s,1));')+'\n'+local('bane')
    k='    if t.x[KEEP] == 0 {'
    files['enemies.rs']=patch(files['enemies.rs'],k,'''    if onboard(t,2){t.x[CURSE]=3;out.draw+=at_cleanup(t)}
'''+k)
    s=patch(files['dealing.rs'],'struct Deal {\n    den: u64,\n    rows:', 'struct Deal {\n    pub(crate) den: u64,\n    pub(crate) rows:')
    s=patch(s,'m.draw.min(10 - size(z.h))','m.draw.min(lacking(z))')
    k='    let (s, n) = prepare(m);'
    s=patch(s,k,k+'\n    if onboard(&s,1){return include_curse(g,m,s,n,physical_slots)}')
    s=patch(s,'while s.x[TOP] != 0 && size(s.h) < 10','while s.x[TOP] != 0 && lacking(&s)>0')
    s=patch(s,'        let room = 10 - size(s.h);','        let room=lacking(&s);')
    k='''        if s.b == 0 {
            s.b = core::mem::take(&mut s.r)
        }'''
    s=patch(s,k,'''        let extra=u8::from(onboard(&s,1));
        if s.b==0 && extra==1{s.x[CURSE]=2;return done(s)}
'''+k)
    s=patch(s,'        let n = size(s.b);\n        let mut att','        let n = size(s.b)+extra;\n        let mut att')
    s=patch(s,'if att == s.b && n <= room','if extra==0 && att == s.b && n <= room')
    s=patch(s,'if !capped && s.b == att','if extra==0 && !capped && s.b == att')
    k='                for (j, w) in items(s.b - att, false) {'
    s=patch(s,k,'''                if extra==1{let mut y=x;y.x[CURSE]=2;rows.push((y,base));}
'''+k)
    files['dealing.rs']=s
@lru_cache(1)
def projector():
    w=projectors();screen=w.project8
    def exact(g,s,b):
        if getattr(g,'separate',False):
            a=sum(n for c,n in b['bag'] if c['kind']=='AscendersBane')
            q=sum(c['kind']=='AscendersBane'for c in b['hand'])
            e=sum(c['kind']=='AscendersBane'for c in b['exhaust'])
            assert a+q+e==1 and s[384]==a+2*q+3*e
        return screen(g,s,b)
    w.project8=w.check.project=w.wire7.project7=exact
    return w
def bind(f):
    w=projector()
    b=f['board'];g=w.Game8(f)
    assert g.enemy==203 and g.count[3]==g.count[49]==g.count[19]==1
    assert set(g.rel)<={'BurningBlood','GoldenPearl','HappyFlower','PotionBelt','Anchor','PetrifiedToad'}
    assert set(b['potions'])<={'SpeedPotion','PotionShapedRock'}
    assert len(g.data)==16 and not(g.gen or g.pp or g.variants or g.marks or g.sale or g.razor)
    assert {c[0] for c in g.data}=={0,1,2,3,6,13,19,24,26,32,37,42,43,49,55,73}
    assert all(not c[1] for c in g.data)
    j=g.tags.index((3,0))
    assert not g.x[381]
    h,d,r=g.init[:3]
    bit=1<<(8*j)
    assert (h+d)&(255*bit)==bit and r==0
    if h&bit:g.x[381]=2;h-=bit
    else:g.x[381]=1;d-=bit
    g.tags[j]=(213,0)
    g.names[j]='Beckon';g.data[j]=(213,0,1,0,0,0);g.separate=True
    other=g.bit;g.bit=lambda c:0 if c['kind']=='AscendersBane' else other(c)
    g.code=[g.enemy,len(g.data),g.strikes,*sum((list(w.wire7.canon(v))for v in g.data),[])]
    g.maxhp=b['max_hp']
    assert 0<b['hp']<=g.maxhp<=120
    g.x[377]=203;g.x[120:122]=[b['hp'],g.maxhp]
    g.init=(h,d,r,*g.x)
    return g
def run(tag='v24',dst='separate'):
    suite({'D':land(3,26000),'W':land(3,72000)},tag,dst,['5_8'],entry=bind)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
