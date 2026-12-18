"""Conservative ID panels. Additional labels may overlap powers."""
from explore import *
STR={'SetupStrikeCard':'temp','FightMe':'persistent','Dominate':'persistent','Inflame':'persistent',
     'DemonFormCard':'delayed','RuptureCard':'delayed','Flex':'temp'}
DRAW={'BattleTrance','PommelStrike','Offering','ShrugItOff','BurningPact','Finesse','MasterOfStrategy'}
CTRL={'StrikeIronclad','DefendIronclad'}
HOOK={'StampedeCard','AggressionCard','HellraiserCard','DemonFormCard','RuptureCard','InfernoCard','CrimsonMantle'}
def groups(c):
    k,lv,ty=c[:3]
    return [g for g,yes in [('power',ty=='Power'),('strength',k in STR),('draw',k in DRAW),('control',k in CTRL)] if yes]
def hand(r):
    return [tuple(c[:3]) for c in r['hand']]
def legal(r):
    h=hand(r)
    return {a:h[i] for a,i in r['cards']}
def play(r):
    return legal(r).get(r['raw'])
def fast(ref):
    p=open_pin(ref)
    return orjson.loads(gzip.decompress(p.read_bytes()))
def anon(s):return sig(['CE0-public',s])[:16]
