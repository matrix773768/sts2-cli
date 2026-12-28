"""Finite-domain admission and integration experiments. All decisions on public data."""
from bane import *
import registry

def gate24(f):
    w=projector();w.bind8()
    b=f['board'];keys=w.math5.ids(b);p=set(b['potions'])
    c=[t['kind']for t in f['deck']]
    if c.count('InfernalBlade')>1:raise AssertionError('more than one automatic grant')
    if keys==('SoulFysh',) and 'Headbutt'in c and len(w.Game8(f).data)==16:return bind(f)
    if keys==('CeremonialBeast',)and 'HellraiserCard'in c and 'AttackPotion'in p:return nested(f)
    if p&set(ITEMS) and keys in [('TerrorEel',),('BygoneEffigy',),('CeremonialBeast',)]:
        return hard(f)
    return shore(f)
def gate26(f):
    from hardships import begin
    w=projector();w.bind8()
    b=f['board']
    if 'AttackPotion'in b['potions']and w.math5.ids(b)==('Byrdonis',):return hard(f)
    if 'PowerPotion'in b['potions']and w.math5.ids(b)==('Vantom',):
        return begin(f,restricted,extra_power=True)
    return gate24(f)
gate26.online=True
def pass26(tag='v26',dst='passage'):
    suite({'Leaf':land(3,0,0),'Tree':land(3,36000)},tag,dst,fresh().keys(),entry=gate26)
def check(tag='v24'):
    w=projector()
    import wire6,wire7
    fail=Counter()
    with observe(tag)as u:
        for k,r in fresh().items():
            prev=get('domain/'+k+'-D0.gz')
            try:
                g=gate24(r['frame']|prev['facts'])
                if not getattr(g,'restricted',False):
                    if g.gen:wire6.fullpool(u,g)
                    if g.pp:wire7.poolcheck(u,g)
                u.menu(g,g.init)
            except Exception as e:
                fail[exc(e)]+=1
                print(k,exc(e))
    print(fail)
def pass24(tag='v24',dst='shoreline'):
    suite({'Leaf':land(3,0,0),'Tree':land(3,36000)},tag,dst,fresh().keys(),entry=gate24)
def scan(dst='shoreline',name='WATER'):
    registry.registry(dst,name,list(get(dst+'/lock.json')['arms']))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
