"""Late coverage expansion. The original 91 natural openings remain the denominator."""
from hardrun import *
import details,market
def gate(f):
    w=details.install()
    cards={c['kind']for c in f['deck']}
    has=bool(set(f['board']['potions'])&set(market.MARKET))
    assert not cards.intersection(details.NAMES[:-1]),'not certified on this encounter'
    g=begin(f,market.binding if has else w.Game8)
    if has:assert g.enemy<201,'generation and boss'
    if 'Afterlife'in cards:
        assert g.enemy in (120,202) and 'Wuppy'not in g.rel
    return g
if __name__=='__main__':
    label,tag,arm,limit,*keys=sys.argv[1:]
    if keys==['all']:keys=list(fresh())
    pilot(label,tag,keys,arm,int(limit),gate)
