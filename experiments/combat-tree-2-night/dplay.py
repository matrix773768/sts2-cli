"""Restricted skills, legal duplicate printed identities and the extra target."""
from scatplay import *
import extend,scatplay
def sample():
    return {q['rank']:dict(q,key=q['rank'])for q in extend.manifest(['card.Distraction'])}
@lru_cache(1)
def init():
    w=ready();expand=scatplay.expanded;project=ferryhard.visible;main=scatplay.map_menu
    pack=w.swarm8.check_pack
    def verify(s,b):
        if s[153]:
            v=w.swarm8;es=b['enemies'][:];x=s[3:]
            for i,j in v.active(s).items():
                e=es[i]
                if x[v.lane(6,j)]and e['attack']:
                    assert x[242+j]in (0,1)
                    p=max(0,9-2*x[242+j]+x[111+j if j<4 else 237]-x[128+j if j<4 else 238])
                    if x[v.lane(9,j)]:p=p*3//4
                    assert e['attack']==[p//2,1]
                    es[i]=dict(e,attack=[p,1])
            b=dict(b,enemies=es)
        return pack(s,b)
    w.swarm8.check_pack=verify
    def use(g,s):
        if s[139]:
            name,info=pool()[s[139]-179]
            if info[:2]in g.tags:
                assert info in g.data and name in ('Taunt','BattleTrance','RageCard')
                t=copy.copy(g);t.count=g.count.copy();t.count[info[0]]+=1
                return t
        return expand(g,s)
    def map_check(w,g,s,u,f):
        if g.enemy!=140:return main(w,g,s,u,f)
        w.project8(g,s,f['board'])
        t=use(g,s);v=w.swarm8.translate(t,s,f,w.wire6.menu)
        if s[139]-83 in scatter2.REFUSE:
            name,_=pool()[s[139]-179]
            def allow(i):
                line=f['detail'][i]
                return not line.startswith('PlayCard')or f['board']['hand'][int(re.search(r'\d+',line).group())]['kind']!=name
            v={k:i for k,i in v.items()if allow(i)}
        assert sorted(v)==u.menu(g,s)
        return v
    def advance(g,s,a,u,hp,nf):
        if g.enemy==140 and a==0:
            t=use(g,s)
            g=copy.copy(g);g.bin=t.bin;g.bit=t.bit
            return w.swarm8.joint(g,s,a,u,hp,nf,w.project8)
        return project(g,s,a,u,hp,nf)
    scatplay.expanded=use;scatplay.map_menu=map_check;ferryhard.visible=advance
    return w
def admit(f):
    w=init();w.wire7.bind7();g=w.Game8(f);b=f['board']
    assert not(g.pp or g.touch or g.gen or g.razor or g.variants or g.sale or g.tangled or g.marks)
    assert len(g.tags)<16 and g.count[251]==1 and (251,0,1,0,0,0)in g.data
    assert g.enemy in (102,104,107,108,124,126,140)
    assert set(b['potions'])<={'FlexPotion','PowderedDemise'}
    assert all(name in ('Taunt','BattleTrance','RageCard')or c[:2]not in g.tags for name,c in pool())
    g.x[120:122]=[b['hp'],b['max_hp']]
    g.init=(*g.init[:3],*g.x)
    return g
