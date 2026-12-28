"""Generated cards in finite public boss fights. After-transfer evidence only."""
from window2 import *
from hardships import begin
import market
def matron(f):
    g=begin(f,market.binding)
    assert g.enemy==204 and set(g.rel)<={'BurningBlood','NeowsTalisman','Wuppy','Lantern','Planisphere','Akabeko'}
    assert not g.count[76]and g.x[377]==204
    return g
def phantom(f):
    w=register();b=f['board']
    g=w.Game8(f)
    assert g.gen and g.enemy==205 and len(g.data)+2<=16 and g.count[76]==1
    assert not(g.pp or g.razor or g.variants or g.sale or g.tangled or g.touch)
    assert set(g.rel)<={'BurningBlood','LavaRock','BookOfFiveRings','WarPaint'}
    assert set(b['potions'])<={'BeetleJuice','PowderedDemise'}
    # Allocate the boss's Wound row first; the temporary generated
    # attack lives in the final free slot. No overlap or eviction.
    g.gen=False
    try:h=begin(f,lambda f:g)
    finally:g.gen=True
    assert h is g and g.data[-1][0]==212 and len(g.data)<16 and g.x[377]==205
    return g
def gate44(f):
    w=register();key=w.math5.ids(f['board'])
    if key==('LagavulinMatriarch',):return matron(f)
    if key==('Vantom',):return phantom(f)
    raise AssertionError(key)
def fallback(g,s,a,u,hp,nf):
    if 'board'in nf and (s[139] or getattr(g,'manual_piles',False))and a==0:
        return env().edge8(g,s,a,u,hp,nf)
    return native_visible(g,s,a,u,hp,nf)
def ready44():
    register()
    ferryhard.visible=fallback
    # postnorth.rerun calls the ferryhard function with dynamic dispatch.
def probe(tag='v43',keys='32_7,36_6'):
    ready44()
    r=fresh(NAT)
    with observe(tag)as u:
        for k in keys.split(','):
            f=r[k]['frame']|get(f'north/{k}-Tree.gz')['facts']
            g=gate44(f)
            print(k,g.tags,g.x[26],env().compare8(g,g.init,u,f))
def run(tag='v43',dst='trace44'):
    ready44()
    rerun(tag,dst,['32_7','36_6'],gate44,script='shore44')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
