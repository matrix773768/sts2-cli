"""Public Trick Shot and Bolas adapters for the local version."""
from pricecheck import *
KEYS59=['50_2','50_3','50_4','50_5']
@lru_cache(1)
def ready59():
    w=ready58()
    original=w.wire7.bind7
    def bind():
        original()
        assert len(w.math5.KINDS)==254
        w.math5.KINDS+=['TrickShot','Bolas']
    w.wire7.bind7=bind;bind()
    return w
def require59(f):
    w=ready59();b=f['board'];cards={c['kind']for c in f['deck']}
    if 'TrickShot'not in cards:return prepare(f)
    assert sum(1 for c in f['deck'] if c['kind']=='TrickShot')==1
    assert not cards&{'Rebound','ThrummingHatchet','BlossomShot','RainShot','HobblingShot','HeavyShot'}
    if 'PowerPotion'in b['potions']:
        assert b['potions']==['PowerPotion','Fortifier']
        t=dict(f,board=dict(b,potions=['SkillPotion','Fortifier']))
        g=w.Game8(t)
        assert g.enemy==128 and not(g.gen or g.pp or g.razor or g.marks or g.variants or g.touch or g.sale or g.tangled)
        assert g.x[26]==51 and g.x[158]==w.math5.POT_CODE['Fortifier']and len(g.data)<16
        assert not g.x[383]and not any(g.x[136:139])and g.count[125]==1
        g.original_pots=tuple(b['potions']);g.views={};g.restricted=True;g.pp=True
        g.x[26]=29;g.x[383]=245
        g=begin(f,lambda t:g)
    elif 'InfernalBlade'in cards:
        # Build the shared deck through the price-aware descriptor, then
        # install the immediate draw listener at exactly the same row.
        assert 'HellraiserCard'in cards and 'RageCard'not in cards
        t=copy.deepcopy(f)
        for c in w.math5.keys(t['board'])+t['deck']:
            if c['kind']=='HellraiserCard':c['kind']='RageCard'
        g=begin(t)
        assert g.gen and g.enemy==201 and g.count[28]==1 and g.count[76]==1
        assert not g.x[383] and len(g.data)<16
        j=g.tags.index((28,0));del g.count[28];g.count[125]=1;g.x[383]=245
        g.names[j]='HellraiserCard';g.tags[j]=(125,0);g.data[j]=(125,0,2,0,0,0)
        g.code=[g.enemy,len(g.data),g.strikes,*sum((list(w.wire7.canon(v))for v in g.data),[])]
        g.init=(*g.init[:3],*g.x)
    else:g=begin(f)
    assert set(g.rel)<={'BurningBlood','Vambrace','Kaleidoscope','CloakClasp','LuckyFysh','ToxicEgg','FestivePopper'}
    assert len(g.data)<=16 and not (g.touch or g.tangled or g.sale or g.variants or g.razor)
    assert {i for i,_ in g.tags}<={0,1,2,3,13,41,149,125,32,56,42,66,76,254,255}
    assert (254,0,1,12,0,1)in g.data
    if g.count[255]:assert g.count[255]==1 and (255,0,0,3,0,1)in g.data
    return g
def probe(tag='v53'):
    w=ready59()
    with observe(tag)as u:
        for k in KEYS59:
            f=fresh(AREA)[k]['frame']|get('south/'+k+'-Tree.gz')['facts']
            try:
                g=require59(f)
                print(k,g.names,w.compare8(g,g.init,u,f),g.rel)
            except Exception:print(traceback.format_exc()[-590:])
def run(tag='v53',dst='curve59',keys=','.join(KEYS59),arms='Leaf,Rotate,Tree,Press'):
    ready59();play(tag,dst,keys,require59,arms,script='flight2')
def proof(dst='curve59',label='ARCING'):prove(ready59(),dst,label,require59)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
