"""Finite-room patches. Reserved wire IDs 220..251 remain price/instance aliases."""
from badlands import *
import details,market
from build1 import replace as patch
from functools import lru_cache
OTHER=['MyShinies']
def engine(files):
    files['api.rs']=patch(files['api.rs'],'INJURY..=AFTER','INJURY..=AFTER|252')
    s=files['actions.rs']
    s=patch(s,'    } else if id == TEAR {','''    } else if id==252 {
        assert_eq!(s.x[ROOM],MATRON);
        s.x[379] // constant public gold, no gold-changing effects in this domain
    } else if id == TEAR {''')
    files['actions.rs']=patch(s,'        AFTER=>{','        252=>(),\n        AFTER=>{')
    files['events.rs']=patch(files['events.rs'],'                | SOLAR8 | FOCUSED | EPIC','                | SOLAR8 | FOCUSED | EPIC | COLD_CARD | MOMENTUM')
    files['effects.rs']=patch(files['effects.rs'],'|118..=122|130)','|118..=122|130|WOUND)')
@lru_cache(None)
def install():
    w=details.install()
    for i in range(220,252):w.CODES[i]=f'@wire{i}'
    w.CODES.update(enumerate(OTHER,252))
    w.bind8()
    return w
def gate2(f):
    from hardships import begin
    w=install()
    names={c['kind']for c in f['deck']}
    if names&set(OTHER):
        assert w.math5.ids(f['board'])==('LagavulinMatriarch',)
        assert 'MyShinies'in names and sum(1 for t in f['deck'] if t['kind']=='MyShinies')==1
        assert set(f['board']['potions'])=={'SkillPotion','EnergyPotion'}
        assert not names.intersection({'Mug','Armaments','InfernalBlade','StampedeCard','Havoc','Cascade'})
        g=begin(f,market.binding)
        gold=f['board']['gold']
        spec,=[v for v in g.data if v[0]==252]
        assert spec[3]==1 and 0<=gold<2560 and not g.x[379]
        g.x[379]=gold//(10 if spec[1]else 20)
        g.init=(*g.init[:3],*g.x)
        return g
    if w.math5.ids(f['board'])==('Vantom',)and 'PowerPotion' in f['board']['potions']:
        # Public extra status slot before the final dynamic power slot.
        def adapt(frame):
            g=w.Game8(frame)
            assert g.pp and not (g.gen or g.razor or g.variants or g.sale or g.touch)
            assert len(g.data)+2<=16 and g.count[49]and not g.count[19]
            return g
        g=begin(f,adapt,extra_power=True)
        return g
    return gate(f)
def check():
    w=install()
    with observe('v17')as u:
        for k in ['3_6','28_5','24_5','15_6']:
            v=get('domain/'+k+'-D0.gz')
            g=gate2(fresh()[k]['frame']|v['facts'])
            m=u.menu(g,g.init)
            if k=='3_6':assert u.call(g,'testqueue',g.init)==['1']
            if k in ('28_5','24_5'):assert u.call(g,'testforce',g.init)==['1']
            if k=='15_6':
                i=g.names.index('MyShinies')
                assert g.x[379]==0
                a=4*i+1
                assert a in m
                for hits in [0,1,3,11]:
                    s=list(g.init);s[382]=hits
                    fee,_,_,_,rows=u.step(g,tuple(s),a)
                    assert len(rows)==1 and not fee
                    t=rows[0][1]
                    assert s[3]+s[6]-t[3]-t[6]==2*hits,(s[3:8],t[3:8],hits)
            print(k,len(m))
def newcomers():
    suite({'Leaf':land(3,0,0),'Thin':land(3,24000),'Wide':land(3,80000)},'v17','ferry',
          ['3_6','24_5','28_5','15_6'],entry=gate2)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
