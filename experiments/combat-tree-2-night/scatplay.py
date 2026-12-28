"""Distraction: retain all skill identities and independently filter action requests."""
from flightfix import *
import scatter2,market
@lru_cache(1)
def pool():
    w=ready();w.wire7.bind7();book=get(market.books()[0]);assert len(book['expected'])==27
    return [(j,w.math5.val(book['cards'][j]))for j in book['expected']]
def expanded(g,s):
    if not s[139]:return g
    assert 179<=s[139]<=205 and not s[140]
    name,info=pool()[s[139]-179]
    t=copy.copy(g);t.count=g.count.copy()
    if s[139]-83 not in scatter2.REFUSE:t.count[info[0]]+=1
    if info[:2]not in g.tags:
        t.data=g.data+[info];t.tags=g.tags+[info[:2]];t.names=g.names+[name]
    else:assert name=='Tremble'and info in g.data
    return t
def inspect_offer(w,g,s,b):
    if not s[139]:return g
    t=expanded(g,s)
    name,_=pool()[s[139]-179]
    assert any(c['kind']==name for c in w.math5.keys(b)+b['top']+b['play']+b['exhaust'])
    if s[41]:
        assert any(c['kind']==name and t.slot(c)+1==s[41]and [0,13]in c['cost_modifiers']for c in b['hand'])
    return t
def map_menu(w,g,s,u,f):
    b=f['board'];w.project8(g,s,b)
    t=expanded(g,s)
    v=w.wire6.menu(t,f)
    if s[139]-83 in scatter2.REFUSE:
        name,_=pool()[s[139]-179]
        def keep(index):
            text=f['detail'][index]
            if text.startswith('PlayCard'):
                c=b['hand'][int(re.findall(r'\d+',text)[0])]
                if c['kind']==name:return False
            return True
        v={k:j for k,j in v.items()if keep(j)}
    mat=u.menu(g,s)
    assert sorted(v)==mat,(v,mat,s[139],f['detail'][:5])
    return v
def project_step(w,g,s,a,u,hp,nf):
    cost,_,_,d,seq=u.step(g,s,a)
    paid=sum(max(0,x-y)for x,y in nf['paid'])
    assert sum(n for n,_ in seq)==d
    opts=Counter();issues=[];b=nf.get('board')
    t=expanded(g,s)
    hand=t.bin(b['hand'])if b and s[139]and not b['choice']else None
    for n,z in seq:
        if cost-128*int(not z[123])!=paid:continue
        if not b:
            if any(z[j]for j in (3,4,5,60))and z[123]:continue
            if (min(g.maxhp,z[123]+6)if z[123]else 0)==nf['settled']:opts[None]+=n
            continue
        if z[123]!=b['hp']or hand is not None and z[0]!=hand:continue
        try:w.project8(g,z,b)
        except (AssertionError,IndexError,ValueError,KeyError):
            if len(issues)<2:issues.append(traceback.format_exc()[-390:])
            continue
        opts[z]+=n
    if len(opts)!=1:
        print('step',a,len(opts),cost,d,paid,s[139],issues[:1],flush=True)
        raise AssertionError((a,len(opts),cost,d,paid))
    (z,n),=opts.items()
    return z,paid,n,d
@lru_cache(1)
def ready():
    w=ready60();bind0=w.wire7.bind7
    def bind():
        bind0();w.math5.KINDS[251]='Distraction';w.math5.KINDS[249]='Stoke'
    w.wire7.bind7=bind;bind()
    project=w.project8;compare=w.compare8;edge=w.edge8;step=ferryhard.visible
    def view(g,s,b):
        if g.count[251]:g=inspect_offer(w,g,s,b)
        return project(g,s,b)
    def legal(g,s,u,f):
        if g.count[251]and s[139]:return map_menu(w,g,s,u,f)
        return compare(g,s,u,f)
    def advance(g,s,a,u,hp,nf):
        if g.count[251]:return project_step(w,g,s,a,u,hp,nf)
        return edge(g,s,a,u,hp,nf)
    def visible(g,s,a,u,hp,nf):
        if g.count[251]and (s[139]or a):return project_step(w,g,s,a,u,hp,nf)
        return step(g,s,a,u,hp,nf)
    w.project8=w.check.project=w.wire7.project7=view
    w.compare8=legal;w.edge8=advance;ferryhard.visible=visible
    return w
def admit55(f):
    ready();g=begin(f)
    assert g.enemy in (122,123,203)and g.count[251]==1
    assert len(g.data)<16 and (251,0,1,0,0,0)in g.data
    assert not(g.sale or g.tangled or g.razor or g.gen or g.pp or g.touch or g.marks or g.variants)
    assert set(g.rel)<={'BurningBlood','LeadPaperweight','Pantograph','Planisphere','Gorget','RainbowRing','Girya'}
    assert set(g.original_pots)<={'LiquidBronze','LuckyTonic','EnergyPotion'}
    assert {i for i,_ in g.tags}<={0,1,2,3,6,14,29,36,37,41,47,130,208,251,213}
    assert all(c[0]==k for c,k in zip(g.data,g.code[3::6],strict=True))
    return g
def run(tag='v55a',dst='skill55',keys='56_3,56_5,56_6',arms='Leaf,Rotate,Tree,Press'):
    ready();play(tag,dst,keys,admit55,arms,script='scatplay')
def proof(dst='skill55',label='SKILL'):prove(ready(),dst,label,admit55)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
