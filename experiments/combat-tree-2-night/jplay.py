"""Application of the published W lottery profile to finite ordinary entries."""
import extend, widegate
from widegate import *
from wideproof import prices as verify
from scatplay import land
def sample():
    return {q['rank']:dict(q,key=q['rank'])for q in extend.manifest(['card.Jackpot'])}
@lru_cache(1)
def init():
    readyj();w=register()
    def moves(g,f):
        b=f['board'];v={}
        for i,line in enumerate(f['detail']):
            numbers=list(map(int,re.findall(r'\d+',line)))
            if line=='EndTurn':a=0
            elif line.startswith('DrinkPotion'):
                assert len(numbers)==1 and numbers[0]<2;a=82 if not numbers[0]else 87
            elif line.startswith('DiscardPotion'):a=83 if not numbers[0]else 91
            elif line.startswith('PlayCard'):
                j,*target=numbers;c=b['hand'][j];k=g.slot(c)
                assert not c['cost_modifiers']and len(target)==int(c['target']=='Enemy')
                t=target[0]if target else 0
                if g.enemy==111 and target:t=int('GasBomb'in b['enemies'][t]['kind'])
                assert t<4 and k<25
                a=(1 if k<16 else 65)+4*k+t
            else:
                assert line.startswith('CombatResolveChoice')
                if not numbers:a=81
                else:
                    k=g.slot(b['choice']['options'][numbers[0]][2]);a=k+(65 if k<16 else 149)
            v.setdefault(a,i)
        return v
    widegate.menu=moves
    return w
def admit(f):
    w=init();w.wire7.bind7();g=w.Game8(f);b=f['board']
    assert not(g.pp or g.touch or g.gen or g.razor or g.variants or g.sale or g.tangled or g.marks)
    assert g.enemy in (4,18,107,108,111,112,124)
    assert (253,0,3,25,0,1)in g.data and g.count[253]==1
    assert not g.count[49] and 'Wuppy'not in g.rel
    assert set(b['potions'])<={'FlexPotion','BloodPotion','EnergyPotion'}
    assert not any(g.x[88:104])and not any(g.x[196:212])and not g.x[336]
    g.x[120:122]=[b['hp'],b['max_hp']]
    g.x[75]=g.x[80]=1
    table={w.math5.tag(c)[0]:(name,w.math5.val(c)) for name,c in get('lottery/prints.json').items()}
    assert sorted(table)==sorted(ZERO)
    table[96]=('GiantRock',(96,0,1,20,0,1))
    return add_types(g,f,[table[k]for k in (14,38,72,50,96,18,10,80,82,95,28)])
