"""Subset with at most one Havoc and one Neow recall. Dynamic queue ownership."""
from tempered import *
HAVOC=['34_2','34_3','34_5','34_6']
MISC=['35_5','45_2']
@lru_cache(1)
def ready48():
    ready47();w=register();prev=w.project8
    def view(g,s,b):
        if s[290]and s[27]in(1,2,3):
            assert g.count[40]==g.count[20]==1 and not any(s[291:294])
            assert g.data[s[290]-1][0]==40 and g.data[s[30]-1][0]==20
            assert [g.slot(c)for c in b['play']]==[s[290]-1,s[30]-1]
            b=dict(b,play=b['play'][1:])
            s=list(s);s[290]=s[30]=0;s=tuple(s)
        return prev(g,s,b)
    w.project8=w.check.project=w.wire7.project7=view
def cap_attack(f):
    # The admitted catalogue response excludes Ashen Strike. Without
    # other exhaust observers the count has no semantic effect.
    w=register();b=f['board'];p=b['potions']
    assert p in (['AttackPotion'],['AttackPotion','FairyInABottle'])
    g=w.Game8(dict(f,board=dict(b,potions=['SkillPotion']+p[1:])))
    assert not (g.gen or g.pp or g.razor or g.variants or g.touch or g.tangled or g.sale)
    assert len(g.data)<16 and not g.count[48]and not g.x[383] and not g.x[75]
    assert g.x[26]==51
    g.gen=True;g.original_pots=tuple(p);g.views={};g.restricted=True
    g.x[26]=w.math5.POT_CODE[p[0]];g.x[383]=245
    g.init=(*g.init[:3],*g.x)
    return g
def enter48(f):
    ready48()
    w=register();b=f['board'];p=b['potions']
    g=begin(f,cap_attack if 'AttackPotion'in p else w.Game8)
    if g.count[40]:
        assert g.count[40]==g.count[20]==1 and g.enemy in(128,120,121,201)
        assert set(g.rel)<={'BurningBlood','NeowsTorment','AmethystAubergine','PetrifiedToad','FestivePopper','LastingCandy'}
        assert {v[0]for v in g.data} <= {0,1,2,3,5,12,20,23,26,27,29,30,40,66,89}
        if 'ColorlessPotion'in p:
            assert len(g.data)<16 and not(g.gen or g.pp or g.razor or g.sale or g.tangled or g.touch or g.variants)
            g.market=True
        assert not g.count[99]and not g.count[94]
    elif g.count[94]:
        assert g.enemy==122 and g.gen and g.restricted and set(g.rel)=={'BurningBlood','NewLeaf'}
        assert set(k for k,_ in g.tags)=={0,1,2,3,13,14,35,43,94}
    else:
        assert g.enemy==128 and p==['DistilledChaos'] and g.count[137] and not g.count[40]
        assert set(k for k,_ in g.tags)=={0,1,2,3,6,12,13,14,43,50,56,137,66}
    return g
def grab(k):
    assert k in HAVOC+MISC
    return fresh(NAT)[k]['frame']|get('north/'+k+'-Tree.gz')['facts']
def probe(tag='v45'):
    ready48();w=register()
    with observe(tag)as u:
        for k in HAVOC+MISC:
            try:
                f=grab(k);g=enter48(f)
                print(k,g.x[75],g.x[26],g.x[158],u.call(g,'testqueue',g.init),w.compare8(g,g.init,u,f),flush=True)
            except Exception as ex:print(k,traceback.format_exc()[-295:])
def run(tag='v45',dst='chain48',keys='34_2,34_3,34_5,34_6,45_2',arms='Leaf,Tree'):
    ready48()
    rerun(tag,dst,keys.split(','),enter48,arms.replace(',',' '),script='hanging')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
