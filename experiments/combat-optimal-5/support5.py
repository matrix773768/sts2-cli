"""Applicability screen. Only facts at combat open plus counters seen in
the legal prefix. No ranks, damage values or policy IDs as input features."""
from batch5 import *
from coverage5 import INERT
from functools import lru_cache

# Pure inventory, reward, shop, precombat heal, rested max HP, or an already
# reflected opening change. The resulting power, opening block, current HP,
# individual card instances and relics with midcombat triggers are not dropped.
PAST=INERT|set(('EmberTea BoomingConch BookOfFiveRings FishingRod LastingCandy StoneHumidifier '
    'PreciseScissors Pantograph AmethystAubergine ToxicEgg TinyMailbox LostCoffer BowlerHat BloodVial '
    'Gorget Anchor Vajra Girya Akabeko BronzeScales OddlySmoothStone').split())
ACTIVE=set(('RippleBasin RedSkull LetterOpener StrikeDummy GremlinHorn Pendulum JossPaper Orichalcum '
    'RazorTooth SparklingRouge OrnamentalFan HappyFlower ArtOfWar Candelabra MiniatureCannon '
    'Vambrace TuningFork CentennialPuzzle PaperPhrog BagOfMarbles BeltBuckle HornCleat Permafrost').split())
PAIRS={('Duplicator','DexterityPotion'),('DropletOfPrecognition','RadiantTincture'),
       ('BlockPotion','ExplosiveAmpoule'),('BlockPotion','SwiftPotion')}
ORDINARY=set('StrikeIronclad DefendIronclad Bash AscendersBane Bludgeon IronWave PommelStrike ShrugItOff Inflame Impervious Dismantle TwinStrike PerfectedStrike Thunderclap Uppercut SetupStrikeCard RageCard Taunt Bully Peck Tremble Clumsy'.split())
SOURCE_TAGS='e1r e2 e3a e4a e5a e6b e7a e8a e9a e10b e11a e12a e13a e14a e15a e16a e17a e18a e19b e20a e21b'.split()
def roots(domain):
    assert domain in ('dev','transfer')
    if domain=='transfer':assert (J/'coverage/expand-lock.json').exists()
    return sorted(int(p.stem)for p in (J/f'coverage/{domain}').glob('*.gz'))
def inventory(f):
    b=f['board'];e=set();c=set();o=set()
    pack=ids(b)
    if pack not in FOES and pack!=('TwoTailedRat',)*3:e.add('roster.'+'+'.join(pack))
    if any(y['hp']!=y['max_hp']or not 0<y['hp']<256 for y in b['enemies']):e.add('enemy.hp-at-start')
    if b['turn']!=1 or b['phase']!='PlayerPlayPhase':e.add('nonopening')
    typed=set()
    for v in f['deck']:
        k=v['kind']
        if k=='InfernalBlade':c.add('generate.attack-timing')
        if k not in KINDS:c.add('card.'+k)
        if v['level']not in [0,1]:c.add('multi-upgrade')
        if v['enchantments']and (k,v['enchantments'])not in [('DefendIronclad',[['Nimble',2]]),('StrikeIronclad',[['Spiral',1]])]:c.add('enchantment.'+k)
        if v['affliction']!='None'or v['cost_modifiers']or v['replay']or v['keywords']!='None':c.add('individual.'+k)
        if k in KINDS:
            try:typed.add(val(v))
            except (ValueError,KeyError,AssertionError):c.add('binding.'+k)
    if len(typed)>16:c.add('type-cap')
    if len(f['deck'])>28:c.add('deck-scale')
    if b['discard']or b['play']or b['exhaust']or b['top']or b['bottom']or len(b['hand'])!=5:c.add('zones')
    # X and unplayable cards are printed -1, exposed 0 in combat.
    def shown(card):
        if card['kind']in ['AscendersBane','Clumsy','PoorSleep','Whirlwind']and card['cost']==-1:return raw(dict(card,cost=0))
        return raw(card)
    if sorted(map(raw,keys(b)))!=sorted(map(shown,f['deck'])):c.add('zone-modifier')
    rel=dict(b['relics'])
    for k in rel:
        if k not in ACTIVE|PAST:o.add('relic.'+k)
    if 'BurningBlood'not in rel:o.add('settlement')
    if 'HappyFlower'in rel and not isinstance(rel['HappyFlower'],int):o.add('flower-memory')
    for r,key in [('TuningFork','prior_skills'),('JossPaper','prior_exhaust'),('Pendulum','prior_turns')]:
        if r in rel and key not in f:o.add('memory.'+r)
    pots=tuple(b['potions'])
    o.update('potion.'+k for k in pots if k not in POT_CODE)
    if pots and len(pots)>1 and pots not in PAIRS:o.add('joint-potions')
    for k,n in b['powers']:
        if k not in ['Strength','Dexterity','Thorns','Vigor','Plating'] or not 0<=n<=255:o.add('power.'+k)
    if b['choice']or b['energy']!=3 or b['max_energy']!=3 or b['stars']:o.add('resources')
    if b['block']>90 or b['hp']<=0:o.add('player-start')
    finite='FairyInABottle'in pots or 'RedSkull'in rel and b['hp']>b['max_hp']//2
    return e,c,o,finite
def signature(f):
    b=f['board']
    return (FOES.get(ids(b),-1),tuple(sorted(val(c)for c in f['deck'])),tuple(sorted(set(dict(b['relics']))&ACTIVE)),
            tuple(b['potions']),tuple(sorted(dict(b['powers']))))
@lru_cache(1)
def seen():
    return {signature(real(k))for tag in SOURCE_TAGS for k in read(J/f'extension/{tag}/dev-checked.json')['rows']}
def joint(f,finite):
    # More complicated interactions require prior differential support.
    if signature(f)in seen():return set()
    b=f['board'];rels=set(dict(b['relics']))&ACTIVE
    i=FOES.get(ids(b),-1)
    ks=Counter(c['kind']for c in f['deck'])
    gaps=set()
    if i not in [0,4,7,18,19,100,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,119,124,125,126,129]:gaps.add('joint.roster')
    if finite:gaps.add('joint.finite')
    if i==109 and any(x in ids(b)for x in ['TrackerRubyRaider']):gaps.add('joint.tracker')
    if i in [113,118,111,109]and ('Thunderclap'in ks or 'GremlinHorn'in rels):gaps.add('joint.area')
    if any(v['enchantments']for v in f['deck']):gaps.add('joint.modifier')
    # Core attack, defense and fixed draws. Admission for unfamiliar
    # combinations is deliberately narrower than the union of unit tests.
    if not set(ks)<=ORDINARY:gaps.add('joint.cards')
    if not rels<={'StrikeDummy','Orichalcum','OrnamentalFan','LetterOpener','HappyFlower','Vambrace','Permafrost','HornCleat','SparklingRouge','MiniatureCannon','RippleBasin'}:gaps.add('joint.listeners')
    if any(k in rels for k in ['OrnamentalFan','LetterOpener'])and i in [105,107,111,113,118]:gaps.add('joint.passive')
    if not set(b['potions'])<={'BlockPotion','ExplosiveAmpoule','FirePotion','DexterityPotion','StrengthPotion','SpeedPotion','SwiftPotion'}:gaps.add('joint.consumable')
    if b['potions']and i in [107,111,113,118,119]:gaps.add('joint.summon-or-control')
    if 'Thorns'in dict(b['powers'])and i not in [0,4,7,18,19,100,101,102,103,104]:gaps.add('joint.reflect')
    # Pre-holdout scope. Bounded mixtures only, exercised by mix3/alt1.
    import mixqa5
    distinct=set(ks)&set(mixqa5.EFFECTS)
    if i in (0,4,7,18,19,100,101,102,103,104,110,112,124,125,126) and len(distinct)<=2 and all(ks[z]==1 for z in distinct) and not {'Anger','Bloodletting'}<=distinct:
        if set(ks)<=ORDINARY|distinct and not ('Rampage'in ks and ks['Rampage']!=1):
            if len(rels)<=2 and rels<=set(mixqa5.RELS) and len(b['potions'])<=1 and set(b['potions'])<=set(mixqa5.POTION):
                gaps.discard('joint.cards')
                gaps.discard('joint.listeners')
                gaps.discard('joint.consumable')
                if 'LiquidBronze'in b['potions']and i not in (0,4,7,18,19,100,101,102,103,104):gaps.add('joint.reflect')
                if 'Plating'in dict(b['powers']) and 'Vambrace'in rels:gaps.add('joint.guard')
                if not set(dict(b['powers']))<={'Strength','Dexterity','Thorns'} and distinct:gaps.add('joint.passive')
    if ks['Rampage']>1:gaps.add('joint.instance')
    return gaps
def screen(k,domain):
    f=real(k,domain);b=f['board']
    e,c,o,finite=inventory(f);block=set()
    if not e|c|o:
        try:
            g=Game(f)
            project(g,g.init,b)
            block=joint(f,finite)
        except (ValueError,KeyError,IndexError,AssertionError,TypeError,OverflowError)as ex:
            q=traceback.extract_tb(ex.__traceback__)[-1]
            block.add('mapping.'+q.name+'.'+str(q.lineno))
    missing=e|c|o|block
    return dict(rank=k,domain=domain,enemy=int(not e),deck=int(not c),other=int(not o),joint=int(not missing),
        enemy_deck=int(not e|c),union=int(not e|c|o),finite=int(finite),missing='|'.join(sorted(missing))or '-',
        formation=' '.join(ids(b)),source=hashfile(J/f'coverage/{domain}/{k}.gz'))
def show(domain):
    rows=[screen(k,domain)for k in roots(domain)]
    print(now(),domain,len(rows),Counter(x['joint']for x in rows))
    print([(q['rank'],q['missing'])for q in rows if not q['joint']])
if __name__=='__main__':show(sys.argv[1])
