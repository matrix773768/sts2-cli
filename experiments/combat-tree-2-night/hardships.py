"""Finite public battle adapter for the natural elite and boss cohort."""
from tnenv import *
from cohort import fresh
from functools import lru_cache
import traceback, copy
BOSSES={('CeremonialBeast',):201,('KinFollower','KinFollower','KinPriest'):202,('SoulFysh',):203,
        ('LagavulinMatriarch',):204,('Vantom',):205,('WaterfallGiant',):206}
@lru_cache(None)
def env():
    t=base()
    import wire8 as w
    # Bind the old data dictionary once in this isolated interpreter.
    if len(w.math5.KINDS)<211:w.bind8()
    w.math5.FOES.update(BOSSES)
    w.extend_ss.EASY.update({120,121,122,123,127,128,*BOSSES.values()})
    import bosswatch
    bosswatch.install(w)
    return w
def exc(e):
    f=traceback.extract_tb(e.__traceback__)[-1]
    return f'{Path(f.filename).stem}.{f.lineno} {type(e).__name__} {str(e)[:120]}'
def begin(f,construct=None,extra_power=False,known_prefix=False):
    w=env()
    b=f['board']
    assert 0<b['hp']<=b['max_hp']<=120 and b['phase']=='PlayerPlayPhase' and not b['choice']
    assert b['turn']==1 and not any(b[x] for x in ['play','discard','exhaust','top','bottom'])
    g=(construct or w.Game8)(f)
    assert g.enemy in {120,121,122,123,127,128}|set(BOSSES.values())
    g.maxhp=b['max_hp']
    g.x[120:122]=[b['hp'],g.maxhp]
    if g.enemy==201:g.x[374],g.x[0]=max(0,g.x[0]-255),min(255,g.x[0])
    if g.enemy==204:
        powers=dict(b['enemies'][0]['powers'])
        assert powers['Asleep']==3 and powers['Plating']==12
        g.x[3]=b['enemies'][0]['block']
    if g.enemy in (203,205):
        assert len(g.data)+int(g.pp)<16 and not(g.gen or g.razor or (g.pp and not extra_power)),'new token slot'
        if g.enemy==205:g.x[378]=dict(b['enemies'][0]['powers'])['Slippery']
        else:assert not g.count[19] or known_prefix,'random insert vs top'
        i=int(g.enemy==203)
        if len(w.math5.KINDS)==212:w.math5.KINDS+=['Wound','Beckon']
        assert w.math5.KINDS[212:214]==['Wound','Beckon']
        v=(212+i,0,i,0,0,0)
        g.data.append(v);g.tags.append(v[:2]);g.names.append(w.math5.KINDS[v[0]])
        g.code[1]+=1;g.code.extend(v)
    if g.enemy>=201:g.x[377]=g.enemy
    assert len(g.x)==384 and all(0<=n<=255 for n in g.x)
    g.init=(*g.init[:3],*g.x)
    return g
def screening():
    w=env()
    ok=Counter();bad=Counter();frames={}
    for k,r in fresh().items():
        f=r['frame'];b=f['board'];p=r['prefix']
        try:
            g=begin(f)
            if g.enemy<201:w.project8(g,g.init,b)
            frames[k]=dict(code=g.code,state=g.init)
            ok[p['enc']]+=1
        except (AssertionError,IndexError,ValueError,KeyError,TypeError,OverflowError) as e:
            frames[k]=dict(error=exc(e))
            bad[exc(e)[:47]]+=1
    save('preview.gz',frames)
    print(len(frames),sum(ok.values()),ok,bad.most_common(12))
if __name__=='__main__':screening()
