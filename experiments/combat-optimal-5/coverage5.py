"""Index by donor, and decode only immutable public entry frames from authorized domains."""
from opt import *
# Effects completed before this combat or outside it. The actual deck, potions, HP,
# and all combat powers are checked separately; these names do not waive those checks.
INERT=set('BurningBlood LavaRock GoldenPearl PhialHolster Pomander Kaleidoscope WingedBoots LeadPaperweight NeowsTorment RegalPillow Pear PotionBelt JuzuBracelet WarPaint ScrollBoxes MealTicket Strawberry WhiteBeastStatue PrayerWheel Whetstone'.split())
REG=set(spec.NAMES.values())
GROUPS={
    'strike-count':'PerfectedStrike',
    'copy-to-discard':'Anger',
    'multi-hit':'Dismantle TwinStrike',
    'retain':'Salvo Equilibrium',
    'mulch':'Cleanse BurningPact',
    'persistent-damage':'Rampage',
    'choose-top':'Headbutt',
    'random-target':'SwordBoomerang',
    'draw-lock':'BattleTrance',
    'free-generate':'InfernalBlade',
    'exhaust-check':'EvilEye AshenStrike',
    'energy-for-hp':'Bloodletting',
    'self-hp':'Hemokinesis BloodWall',
    'area':'Thunderclap Breakthrough',
    'temporary-cost':'Unrelenting SetupStrikeCard',
    'play-top':'Havoc',
}
FAMILY={k:key for key,v in GROUPS.items()for k in v.split()}
def tags(z):
    f=z['init'];b=f['board'];r=z['row'];c=f['deck']
    roster=[];deckmiss=set();player=set()
    if r['enc']not in REG:roster.append('enemy.'+r['enc'])
    else:
        i=IDS.index(r['enc'])
        hp=tuple(v['hp']for v in b['enemies'])
        if hp+(0,)*(2-len(hp))not in spec.HP[i]:roster.append('roster.'+str(i))
        g=state(i,hp)
        g=(*g[:7],int(i==0),*g[8:])
        if not matches(0,g,dict(b,powers=[])):roster.append('phase-or-enemy-modifier')
    ks=Counter(y['kind']for y in c)
    ordinary=Counter({'StrikeIronclad':5,'DefendIronclad':4,'Bash':1,'AscendersBane':1})
    if any(ks[k]!=v for k,v in ordinary.items()):deckmiss.add('multiplicity/removal')
    added=ks-ordinary
    if len(c)>13 and sorted(added.elements())not in [['Bludgeon']*3,['Bludgeon','Bludgeon','ShrugItOff']]:deckmiss.add('general-deck')
    for y in c:
        k=y['kind']
        if k not in NAMES2+CARDS:deckmiss.add(FAMILY.get(k,'effect.'+k))
        if y['level']:deckmiss.add('upgraded')
        if y['enchantments']or y['affliction']!='None' or y['cost_modifiers']or y['replay']:deckmiss.add('individual-card')
    if Counter(v['kind']for v in b['hand'])+Counter({})+sum((Counter({card['kind']:n})for card,n in b['bag']),Counter())!=ks:deckmiss.add('starting-zones')
    for k,v in b['relics']:
        if k not in INERT:player.add('relic.'+k)
    for item in b['potions']:player.add('potion.'+item)
    for effect,amount in b['powers']:player.add('power.'+effect)
    if b['block']:player.add('opening-block')
    if b['energy']!=3 or b['max_energy']!=3:player.add('opening-energy')
    if b['choice']or b['top']or b['bottom']or len(b['hand'])!=5:player.add('special-opening')
    return sorted(roster),sorted(deckmiss),sorted(player)
def survey(domains=('dev',)):
    m=split();out=[];index=panel()
    assert Counter((r['room'],r['origin'])for r in index)=={(k,l):n for k in ['Weak','Normal']for l,n in [('deep1',128),('od1-fresh',3968)]}
    assert sum(r['enc']in REG and r['origin']=='od1-fresh'for r in index)==695
    for r in index:
        w=r['world_key'];dom=m[w]
        if dom!='excluded'and dom not in domains:continue
        val=dict(entry=r['entry_key'],donor=w,status='excluded',missing='',room=r['room'],encounter=r['enc'],reason='DL1 reserved donor',rank=int(r['rank']),source=r['origin'],domain=dom,
            enemy='',deck='',other='',joint='',mods='',cards='',hp='',relics='',potions='',initial='')
        if dom in domains:
            p=J/f"coverage/{dom}/{r['rank']}.gz"
            if not p.exists():val.update(status='unknown',reason='unrestored')
            else:
                z=read(p);assert z['row']==r
                f=z['init'];b=f['board'];e,c,k=tags(z)
                val.update(status='known',reason='',missing='|'.join(sorted(set(e+c+k)))or '-',enemy=int(not e),deck=int(not c),other=int(not k),joint=int(not e+c+k),mods=len(c),
                    cards=' '.join(y['kind']+'+'*y['level']for y in f['deck']),hp=b['hp'],relics=' '.join(k[0]for k in b['relics']),potions=' '.join(b['potions']),initial=hashfile(p))
        out.append(val)
    return out
def rank():
    rows=[r for r in survey() if r['domain']=='dev']
    sheet('COVERAGE-DEV',rows);result=spec.coverage(rows)
    store('coverage/rank.json',dict(ranking=result,code=hashfile(HOME/'coverage5.py'),at=now()))
    print(len(rows),result['missing'],[(k,sum(r[k]for r in rows))for k in ['enemy','deck','other','joint']])
    print([(r['rank'],r['missing'])for r in rows if len(r['missing'].split('|'))<=3])
if __name__=='__main__':rank()
