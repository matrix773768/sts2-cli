"""Public construction gates. Every decision requires a recomputed predicate and matching content."""
from wire8 import *
from collections import defaultdict
@lru_cache(None)
def sources():
    preflight()
    return read(Z/'gates.gz'),read(Z/'memory-all.gz')
@lru_cache(None)
def layer_risks():return read(Z/'layers.gz')
@lru_cache(None)
def revival_ledger():return read(Z/'life8.gz')
def restored(r,f):
    if 'LizardTail'in r['rels']:
        from life8 import life_fact
        data=revival_ledger()[r['rank']]
        assert data['key']==key(r)and data['armed']==life_fact(data['ledger'])
        f=dict(f,tail_armed=data['armed'])
    mem=sources()[1].get(r['rank'])
    if mem:
        assert mem['key']==key(r)
        facts,errs=derive(set(r['rels']),mem['history'],mem['pet'])
        assert facts==mem['facts']and set(errs)<=set(mem['gaps'])and set(mem['gaps'])-set(errs)<={'paper.last'}
        for n,v in facts.items():assert f.get(n,v)==v
        return dict(f,**facts)
    assert not NEED.intersection(r['rels'])
    return f
def displays(c):
    return raw(dict(c,cost=0)if c['cost']==-1 and c['kind']in ('AscendersBane','Clumsy','PoorSleep','Whirlwind','Injury','Cascade','Volley','Dazed')else c)
def gate_public(r,f,a):
    assert a['key']==key(r)and a['public']==r['public']==sha(raw(f))
    b=f['board'];rel=set(dict(b['relics']));k={c['kind'] for c in f['deck']};pots=b['potions'];p=set(pots)
    assert rel==set(r['rels'])and pots==r['pots']
    foe=math5.FOES.get(math5.ids(b));n=len(b['enemies'])
    z=set(a['seven'])
    def veto(cond,block):
        if cond:z.add(block)
    rawz=set(z)
    if r['rank']in layer_risks():
        z2=layer_risks()[r['rank']];assert z2['key']==a['key']and z2['public']==a['public']
        z.update(z2['extra'])
    facts=restored(r,f)
    if 'VexingPuzzlebox'in rel:
        t=extend_opening(facts)
        if (t.get('open_generation') and b['turn']==1 and b['phase']=='PlayerPlayPhase'and not b['choice']
          and not any(b[j] for j in ('discard','play','exhaust','top','bottom'))
          and 6<=len(b['hand'])<=8 and Counter(map(displays,math5.keys(b)))==Counter(map(displays,t['deck']))):
            facts=f=t;k={c['kind']for c in t['deck']}
            z-={'relic.VexingPuzzlebox','zone-modifier','zones'}
            veto(p&{ATT,PP,'LiquidMemories','TouchOfInsanity','GamblersBrew','BottledPotential','BlessingOfTheForge'}or k&{BL,'StampedeCard','HellraiserCard','Armaments','OneTwoPunchCard'},'opening.grant')
            if f['deck'][-1]['kind'] not in math5.KINDS:z.add('opening.'+f['deck'][-1]['kind'])
    if 'UnsettlingLamp'in rel:
        veto(foe==140 or p&{ATT,PP} or k&{BL,'ViciousCard','Mangle','StampedeCard','HellraiserCard'},'lamp.stack')
    if 'BottledPotential'in p:
        veto(k&{BL,'HellraiserCard'} or p&{ATT,PP,'LiquidMemories'} or rel&{'Abacus','Sundial','GamblingChip'},'shuffle.grants')
    # Separately recomputed comparisons at the public stop. No generic "zone" waiver.
    if b['turn']==1 and b['phase']=='PlayerPlayPhase'and not b['choice']and b['max_energy']==3 and not b['stars']:
        if (2 if 'Bread'in rel else 3)<=b['energy']<=6 and rel&{'Bread','HappyFlower','Lantern','VenerableTeaSet'}:z.discard('resources')
        if not any(b[j] for j in ('discard','play','exhaust','top','bottom')) and 5<=len(b['hand'])<=8 and rel&{'BagOfPreparation','Pendulum'}:
            z-= {'zones','opening-seven'}
    if 'zone-modifier'in z:
        live=math5.keys(b)
        if Counter(map(displays,live))==Counter(map(displays,f['deck'])):z.discard('zone-modifier')
        elif rel&{'StoneCracker','Bellows'} and Counter(c['kind']for c in live)==Counter(c['kind']for c in f['deck'])and all(c['affliction']=='None'and not c['cost_modifiers'] and not c['replay']and c['keywords']=='None'and c['level']in(0,1)for c in live):
            z.discard('zone-modifier')
    if 'enemy.hp-at-start'in z and rel&{'MercuryHourglass','FestivePopper'}and all(0<e['hp']<=e['max_hp']<=255 for e in b['enemies']):
        z.discard('enemy.hp-at-start')
    z-={'relic.'+name for name in rel & (PAST|HOOKS.keys()|{'Wuppy','Nunchaku'})}
    z-={'card.Injury','listener.Candelabra','listener.ArtOfWar'}
    if NEED&rel:
        ledger=sources()[1][r['rank']]
        _,gaps=derive(rel,ledger['history'],ledger['pet'])
        if not gaps:z-={'memory.TuningFork','memory.Pendulum','memory.JossPaper','fork.counter'}
        else:z.update(gaps)
    if 'Wuppy'in rel:
        veto('wuppy'not in facts,'pet.display')
        veto(p&{ATT,PP}or k&{'InfernalBlade','Mangle'}or foe==128,'pet.reaction')
    if rel&{'Kusarigama','ParryingShield'}:
        veto(foe in (113,128)or 'GremlinHorn'in rel or k&{'JuggernautCard','JugglingCard'}or
             (n>1 or foe in (111,118))and (k&{'OneTwoPunchCard','HellraiserCard','PanacheCard'} or p&{'Duplicator',PP,ATT}or
             any(['Spiral',1]in c['enchantments']for c in f['deck'])),'random.relic')
    if rel&{'StoneCalendar','MercuryHourglass','Kusarigama','ParryingShield'}:
        veto(foe in (107,111,113,115,116,118,128)or 'GremlinHorn'in rel and n>1,'relic.death')
    if 'ParryingShield'in rel:
        veto(foe in (115,116,*MIX.values())or k&{'StampedeCard','Feed'} or rel&{'MeatOnTheBone'} or PP in p,'late.guard')
    if 'Kusarigama'in rel:
        veto(k&{'Thrash','HellraiserCard','InfernalBlade'}or p&{PP,ATT}or k&{'SwordBoomerang','RipAndTear','Cinder','Pillage'} and
            (k&{'OneTwoPunchCard','StampedeCard'} or 'Duplicator'in p or foe==105),'kusa.continuation')
    if 'TuningFork'in rel:
        veto(k&{'JuggernautCard','Havoc','Cascade','HellraiserCard'}or PP in p,'fork.listen')
    if rel&{'IntimidatingHelmet','CaptainsWheel'}:
        veto(k&{'JuggernautCard'}or PP in p,'grant.interrupt')
    if 'IntimidatingHelmet'in rel:
        veto(k&{'OneTwoPunchCard','StampedeCard','Whirlwind'}or p&{'Duplicator',PP,ATT}or 'InfernalBlade'in k,'helmet.autoplay')
    if 'Pocketwatch'in rel:
        veto(k&{'HellraiserCard','StampedeCard'} or PP in p,'watch.nested')
    if rel&{'Kunai','Shuriken','Nunchaku'}:
        veto(k&{'HellraiserCard'}or PP in p,'third.chain')
    if rel&{'Kunai','Shuriken'}:
        veto(k&{'Thrash','RipAndTear','SwordBoomerang','InfernalBlade'}or ATT in p,'third.fork')
    if 'JossPaper'in rel:
        veto(k&{'InfernalBlade','DarkEmbraceCard','HellraiserCard','SecondWind','FiendFire','HowlFromBeyond'}or p&{ATT,PP,'Ashwater'},'paper.order')
    z-={'vicious.nonattack','rupture.turnloss','vicious.hook'}
    if 'ViciousCard'in k or PP in p:
        veto(k&{'HellraiserCard','OneTwoPunchCard'}or 'Duplicator'in p,'draw.cross')
    # S6 and S7 had early exits. Check all reachable pool and hook risks when another axis opens.
    if ATT in p or BL in k:
        z-={'potion.AttackPotion','generation.attack'}
        if all(c in math5.POT_CODE for c in pots):z.discard('pair.codec')
        z.update(wire6.final_barriers(r,f))
    if PP in p or set(family)&k:
        z.update(set(barriers7(r,f,{'blocks':[]}))-{'vicious.nonattack'})
    if foe==111 and ('DistilledChaos'in p or 'Cascade'in k):
        veto(any(c['card_type']=='Skill' and c['kind']not in
          ('DefendIronclad','Tremble','ShrugItOff','Flex','BodyDouble','Armaments','Defy','TrueGrit','Entrench','Headbutt')
          for c in f['deck']) or BL in k or p&{ATT,PP},'mist.result')
    if foe==109:z.discard('joint.tracker')
    if 'RedMask'in rel and foe in extend_ss.EASY:z.discard('red.binding')
    z-={'potion.'+name for name in p if name in ITEMS8}
    if len(pots)==2 and all(n in math5.POT_CODE for n in p)and p&(ITEMS8.keys()|HEALTH):
        z.discard('pair.codec')
    if 'RedSkull'in rel or p&HEALTH:
        z.discard('life.binding')
        veto(foe==105 and k&{'SwordBoomerang','RipAndTear','RageCard','StampedeCard','Whirlwind','OneTwoPunchCard','Pillage','Cinder'} or BL in k or ATT in p or PP in p,'hp.ordered')
        if 'FairyInABottle'in p:
            veto(len(pots)!=len(p)or rel&{'BeltBuckle','ReptileTrinket'},'fairy.chain')
    if 'ReptileTrinket'in rel:
        veto(p&{ATT,PP,'DropletOfPrecognition','LiquidMemories','Ashwater'},'trinket.after')
    if 'PowderedDemise'in p:
        veto(foe in (107,111,113,115,116,118,119,128)or 'GremlinHorn'in rel,'demise.spawn')
    if 'PotionShapedRock'in p:
        veto(foe in (107,111,113,118,128)or 'GremlinHorn'in rel,'rock.death')
    if 'LuckyTonic'in p:
        veto(foe==105 or ATT in p or 'InfernalBlade'in k,'buffer.reaction')
    if 'StableSerum'in p:
        veto(p&{PP,ATT,'LiquidMemories'}or k&{'InfernalBlade','HellraiserCard','Stoke'},'retain.grant')
    if 'GlowwaterPotion'in p:
        veto(k&{'DarkEmbraceCard','HowlFromBeyond','JuggernautCard','HellraiserCard','StampedeCard','InfernalBlade'}or p&{PP,ATT,'LiquidMemories'}or rel&{'JossPaper'},'glow.exhaust')
    if 'Fortifier'in p:
        veto(k&{'BodySlam','RageCard','BarricadeCard','Entrench'}or 'PowerPotion'in p or foe==105,'fortifier.large')
    if 'PotionOfBinding'in p:
        veto(k&{'ViciousCard'}and foe in (113,111)or PP in p,'binding.draw')
    if 'LizardTail'in rel:
        z.discard('relic.LizardTail')
        veto(facts.get('tail_armed')is None or p&{ATT,PP,'FairyInABottle'}or k&{'InfernalBlade','StampedeCard','Feed'}or foe==105,'revival.history')
    if p&{'ShacklingPotion','BeetleJuice'}:
        veto(foe in (111,113,118,128,140,*MIX.values())or pots.count('ShacklingPotion')>1 or p&{ATT,PP}or BL in k,'potion.lanes')
        veto('BeetleJuice'in p and foe not in (4,100,101,102,103,104,115,116,117,119,129),'shrink.intent')
    if 'RingingTriangle'in rel and dict(b['powers']).get('RetainHand')==1 and not (p&{ATT,PP,'LiquidMemories'}or k&{BL,'HellraiserCard','StampedeCard'}):
        z-={'relic.RingingTriangle','power.RetainHand'}
    if 'GhostSeed'in rel and not (k&{'JugglingCard','HellraiserCard','Armaments','ExpectAFight','AggressionCard','PrimalForce','SculptingStrike','HowlFromBeyond','DarkEmbraceCard','JuggernautCard'} or
        rel&{'RazorTooth','JossPaper','BurningSticks','CharonsAshes'} or p&{'BlessingOfTheForge','TouchOfInsanity'}or any(c['enchantments']for c in f['deck'])):
        z.discard('relic.GhostSeed')
    if 'MummifiedHand'in rel and not (PP in p or any(c['card_type']=='Power'for c in f['deck'])):
        z.discard('relic.MummifiedHand')
    if 'MysticLighter'in rel:
        veto(any(c['card_type']=='Attack'and c['enchantments']and (marker(c)//16 not in (1,5) or c['target']=='Random' or c['kind']=='Thrash') for c in f['deck']),'lighter.mod')
    if 'ChemicalX'in rel:
        veto(k&{'Volley','Cascade'}or (k&{'Whirlwind',BL}or ATT in p)and (foe in (105,113,128,140)or 'IceCream'in rel),'chemical.chain')
    if 'BurningSticks'in rel:
        veto(k&{'Havoc','Cascade','FiendFire','HellraiserCard','StampedeCard','JugglingCard','Cinder','SecondWind','TrueGrit','DaggerThrow','HowlFromBeyond','DarkEmbraceCard','NeowsFury','Brand','BurningPact','Offering','InfernalBlade','Thrash','PrimalForce'}or
             p&{'Ashwater','GhostInAJar','LiquidMemories','TouchOfInsanity','Duplicator','DistilledChaos',ATT,PP}or rel&{'UnceasingTop','CharonsAshes','RazorTooth','JossPaper','GhostSeed'}or any(c['enchantments']for c in f['deck']),'sticks.order')
    if 'PenNib'in rel:
        z.discard('relic.PenNib')
        veto(k&{'Thrash','RipAndTear','SwordBoomerang','InfernalBlade','HellraiserCard'}or p&{ATT,PP},'nib.special')
    for c in facts['deck']:
        mark=marker(c)
        if mark<=0:continue
        label=c['kind']
        z.discard('enchantment.'+label)
        group=[d for d in f['deck']if (d['kind'],d['level'])==(label,c['level'])]
        veto(mark>=48 and len(group)!=1 or any(marker(d)!=mark for d in group)and
             (k&{'JugglingCard','HellraiserCard','ExpectAFight','PrimalForce'}or p&{'TouchOfInsanity','BlessingOfTheForge'}),'glyph.duplicate')
        veto(ATT in p or PP in p or BL in k or 'RazorTooth'in rel or k&{'AggressionCard','Armaments','SculptingStrike'},'glyph.variant')
        veto(mark>=48 and (k&{'JugglingCard','HellraiserCard','OneTwoPunchCard'}or 'Duplicator'in p or label in ('Anger','RipAndTear','Pillage','Thrash','SwordBoomerang','Havoc','Cascade')),'glyph.replay')
        veto(mark//16==1 and (c['target']=='Random'or label in ('Thrash','BodySlam')),'glyph.damage')
        veto(mark//16==2 and (not c['block']or label=='SecondWind'),'glyph.block')
        veto(mark//16==4 and c['card_type']!='Power','glyph.draw')
    if foe in (107,111,113):
        if foe!=113 or not ('LetterOpener'in rel or k&{'SwordBoomerang','RipAndTear','JuggernautCard'} or 'InfernoCard'in k and k&{'CrimsonMantle','Hemokinesis','Breakthrough','Bloodletting','Offering','BloodWall','Brand','FlameBarrierCard'}):
            z.discard('death.secondary')
    if foe in (107,115,116,118):z.discard('death.reflect')
    if foe in (111,118):z.discard('summon.potion-index')
    if not k&{'Brand','HowlFromBeyond','Pillage','Cascade','Havoc','StampedeCard','Headbutt','DaggerThrow','Cinder','Thrash','SwordBoomerang','RipAndTear','UnceasingTop'} and not(foe==105 and k&{'RageCard','DaggerSpray','OneTwoPunchCard'}):z.discard('puzzle.trigger')
    if 'GremlinHorn'in rel and foe not in (111,113,118,128,140) and not(k&{'DarkEmbraceCard','SwordBoomerang','RipAndTear','Headbutt','StampedeCard','OneTwoPunchCard','Havoc','Cascade','InfernoCard','DaggerThrow','Pillage','Thrash','NeowsFury','JuggernautCard','JugglingCard','ViciousCard','PanacheCard','Automation','Rebound','Caltrops','FlameBarrierCard'} or
        rel&{'LetterOpener','BronzeScales','Kusarigama','ParryingShield','CharonsAshes','UnceasingTop','JossPaper'} or p&{'FirePotion','ExplosiveAmpoule','LiquidBronze','Duplicator',ATT,PP}):
        z.discard('horn.continuation')
    if foe!=105 and not k&{'InfernoCard','CrimsonMantle','RuptureCard'}:z.discard('pending.injury-drain')
    if 'Permafrost'in rel and PP not in p and not k&{'JuggernautCard','HellraiserCard','FeelNoPainCard','JugglingCard'}:z.discard('frost.power')
    if foe==113 and not(k&{'SwordBoomerang','RipAndTear','StampedeCard','JuggernautCard','DarkEmbraceCard','FeelNoPainCard','ViciousCard'}or rel&{'LetterOpener','GremlinHorn','JossPaper','CharonsAshes','UnceasingTop'}):z.discard('surprise.fork')
    if foe in (107,111,115,116,118):
        if 'GremlinHorn'not in rel:z.discard('relic.death')
    if foe==113 and 'MercuryHourglass'in rel and not rel&{'StoneCalendar','Kusarigama','ParryingShield','GremlinHorn'}and not k&{'InfernoCard','CrimsonMantle'}:z.discard('relic.death')
    if foe in (107,113) and 'PotionShapedRock'in p and 'GremlinHorn'not in rel:z.discard('rock.death')
    if 'Pillage'in k and not (k&{'HellraiserCard','StampedeCard'}or PP in p):
        z.discard('pending.draw-scale')
    if 'StampedeCard'in k and sum(c['kind']=='Bash'for c in f['deck'])==1 and any(map(wide1.sown,f['deck']))and not (k&{'Havoc','OneTwoPunchCard','Armaments','Cascade'} or p&{'Duplicator',ATT,PP}or 'RazorTooth'in rel):
        z-={'sown.binding','enchantment.Bash'}
    if 'ExpectAFight'in k:
        counts=Counter((c['kind'],c['level'])for c in profile(f)['deck']if c['card_type']=='Attack'and c['base_cost']>0 and c['kind']!='StrikeIronclad')
        z.discard('discount.copies')
        if any(n>1 for n in counts.values()):
            veto(foe==112 or 'RazorTooth'in rel or p&{ATT,PP,'LiquidMemories','BlessingOfTheForge'}or
                 k&{'InfernalBlade','Armaments','AggressionCard','SculptingStrike','JugglingCard','Thrash','Havoc','Cascade'}or
                 sum(c['kind']=='Rampage'for c in f['deck'])>1 or
                 any(c['enchantments']and counts[c['kind'],c['level']]>1 for c in f['deck']),'discount.alias')
        if foe==112:veto(any(n>1 for n in Counter((c['kind'],c['level'])for c in f['deck']if c['card_type']=='Attack'and c['base_cost']==0 and c['kind']!='Anger').values()),'discount.zero')
        if not ('Stomp'in k and foe==112) and 'LiquidMemories'not in p:z.discard('pending.discount-price')
        if foe!=112 and not(k&{'OneTwoPunchCard','JugglingCard'}or p&{'Duplicator','LiquidMemories'}):z.discard('discount.spiral')
        if 'SoldiersStew'not in p:z.discard('discount.strike-mask')
        veto(k&{'HellraiserCard','JugglingCard','AggressionCard'}or PP in p,'discount.transform')
    if 'Thrash'in k:
        z.discard('pending.Thrash')
        veto(foe==113,'fold.surprise')
        veto(sum(c['kind']=='Thrash'for c in f['deck'])!=1 or
             k&{'ExpectAFight','FeelNoPainCard','DarkEmbraceCard','HellraiserCard','MindBlast','HowlFromBeyond','InfernalBlade','JugglingCard','Conflagration'}or
             p&{ATT,PP,'LiquidMemories'}or rel&{'PenNib','JossPaper','RazorTooth','OrnamentalFan'} or {'BodySlam','RageCard'}<=k,'fold.listener')
    fresh=k.intersection(CARD8)
    if fresh:
        z-={'card.'+name for name in fresh}
        veto(k&{'Armaments','AggressionCard','JugglingCard','SculptingStrike','HellraiserCard'}or rel&{'RazorTooth'}or PP in p or ATT in p or BL in k,'card.dynamic')
        veto('Duplicator'in p or 'OneTwoPunchCard'in k and any(c['kind']in fresh and c['card_type']=='Attack'for c in f['deck']),'card.repeat')
        if 'StampedeCard'in k:veto(any(c['kind']in fresh-{'WahKi','WahCho','SweepingBeam','LeadingStrike','Feed','WahTouch','KiWhip','Backstab','SuckerPunch','CelestialMight','WahBlast','BowSmack','HandOfGreed','Omnislice','DebilitateCard','WahHammer','Slice'} and c['card_type']=='Attack'for c in f['deck']),'card.auto')
        if k.intersection(CARD8[14:]):
            veto(k&{'Havoc','Cascade','FiendFire','HellraiserCard'} or p&{'DistilledChaos','SoldiersStew','BlessingOfTheForge'},'visitor.queue')
        if 'Ricochet'in k:veto(foe in (105,113,128,140)or rel&{'Kusarigama','GremlinHorn','UnceasingTop'} or k&{'JuggernautCard','PanacheCard','Rebound'},'ricochet.order')
        if 'MomentumStrike'in k:veto(k&{'ExpectAFight','PrimalForce'} or p&{'LiquidMemories','TouchOfInsanity'} or foe==112 or sum(c['kind']=='MomentumStrike'for c in f['deck'])>1,'momentum.alias')
        if 'Turbo'in k:veto(k&{'Pillage','Automation','Thrash','HellraiserCard','StampedeCard'}or foe in (113,128,140)or p&{'TouchOfInsanity'},'void.order')
        if 'Strangle'in k:veto(foe in (105,111,113,118,128,140)or k&{'PanacheCard','JugglingCard','JuggernautCard','StampedeCard','SeekerStrike','SwordBoomerang','RipAndTear','Volley','Thrash','Pillage'}or
             rel&{'GremlinHorn','UnsettlingLamp','Kusarigama'} or any(['Spiral',1]in c['enchantments']for c in f['deck']),'strangle.sequence')
        if 'SeekerStrike'in k:
            forms=defaultdict(set)
            # Equal grade variants can still differ on private entity or mutable cost.
            # CardModelKeyV0113 sorts upgrades independently before they can tie.
            for c in f['deck']:forms[c['kind'],c['level']].add(raw(c))
            veto(any(len(forms[v])>1 for v in forms)or k&{'Headbutt','Rebound','ExpectAFight','JugglingCard','PrimalForce','RageCard','JuggernautCard'}or
                 p&{'TouchOfInsanity','LiquidMemories','DropletOfPrecognition'} or rel&{'Kusarigama','GremlinHorn','OrnamentalFan','UnceasingTop'}or foe in (113,128,105),'seek.order')
        if 'HandOfGreed'in k:veto(rel&{'BloodyIdol','CeramicFish'},'gold.trigger')
        if 'MourningBlow'in k or k&{'LeadingStrike','SorrowfulStrike','Vitriol','GunkUp','CollisionCourse'}:
            veto(k&{'Rebound','ExpectAFight','PrimalForce'}or rel&{'GremlinHorn'}or p&{'TouchOfInsanity','LiquidMemories'},'token.alias')
        if 'Ftl'in k:veto('OneTwoPunchCard'in k or 'StampedeCard'in k or any(['Spiral',1]in c['enchantments']for c in f['deck']),'ftl.repeated')
        if 'TheBombCard'in k:
            veto(foe in (113,128,140)or rel&{'GremlinHorn','StoneCalendar'}or k&{'StampedeCard','Cascade','Havoc'} or sum(c['kind']=='TheBombCard'for c in f['deck'])>1,'bomb.chain')
        if 'ThrummingHatchet'in k:
            veto(k&{'AggressionCard','Havoc','Cascade','JugglingCard','HellraiserCard','AshenStrike','PactsEnd','HowlFromBeyond','Automation'}or p&{'LiquidMemories','StableSerum','TouchOfInsanity'}or
                 sum(c['kind']=='ThrummingHatchet'for c in f['deck'])>1,'return.identity')
        if 'Volley'in k:
            veto(foe in (105,113,118,128)or k&{'ExpectAFight','JuggernautCard'}or rel&{'Kusarigama','IceCream','PenNib','MiniatureCannon','Kunai','Shuriken','GremlinHorn'}or 'LiquidMemories'in p,'volley.stream')
        if HEAL_CARDS&k:
            veto(foe in (105,113,128)or rel&{'Wuppy','GremlinHorn'}or b['max_hp']>116,'health.fatal')
        if 'PanacheCard'in k:
            veto(foe in (107,111,113,118,128)or k&{'Havoc','Cascade','StampedeCard','SwordBoomerang','RipAndTear','Volley','Thrash','Pillage'}or
                 rel&{'GremlinHorn','Kusarigama','LetterOpener'}or any(c['kind']=='StrikeIronclad'and c['enchantments']for c in f['deck'])or
                 sum(c['kind']=='PanacheCard'for c in f['deck'])>1,'panache.sequence')
        if 'Automation'in k:
            veto(k&{'Pillage','Havoc','Cascade','StampedeCard'}or sum(c['kind']=='Automation'for c in f['deck'])>1,'auto.draw')
        if 'Rebound'in k:
            veto(k&{'StampedeCard','Thrash','Cinder','Pillage','Havoc','Cascade','TrueGrit','BurningPact','DaggerThrow','Brand','SwordBoomerang','RipAndTear','Volley','Cleanse'}or
                 'GremlinHorn'in rel or 'DropletOfPrecognition'in p or any(['Spiral',1]in c['enchantments'] for c in f['deck']),'rebound.wait')
        if 'Entrench'in k:veto(k&{'BarricadeCard','BodySlam','RageCard','Unmovable'}or 'Vambrace'in rel,'entrench.mod')
        if 'DaggerSpray'in k:veto(foe in (105,107,111,113,118,128)or 'GremlinHorn'in rel,'spray.death')
        if fresh&{'PanacheCard','Automation'} and 'Permafrost'in rel:z.add('frost.power')
    if rel&{'TungstenRod','BeatingRemnant','SelfFormingClay','DemonTongue'}:
        veto(foe==105 or p&{ATT,PP} or BL in k,'hits.chain')
        veto('TungstenRod'in rel and ('BeatingRemnant'in rel or 'LuckyTonic'in p),'hit.order')
        if 'DemonTongue'in rel:veto(foe in (115,116,118,128)or rel&{'Wuppy','RedSkull'}or p&{'FairyInABottle'},'tongue.side')
    if rel&{'CloakClasp','SelfFormingClay','SturdyClamp'}:
        veto(k&{'JuggernautCard','BodySlam'}or PP in p or 'ParryingShield'in rel,'next.guard')
    if 'MeatOnTheBone'in rel:
        veto('ChosenCheese'in rel or 'StampedeCard'in k or PP in p,'meat.end')
    if 'CharonsAshes'in rel:
        veto(foe in (107,111,113,115,116,118,128)or k&{'StampedeCard','HellraiserCard','SecondWind','FiendFire','HowlFromBeyond','Havoc','Cascade','JuggernautCard'}or p&{ATT,PP}or 'GremlinHorn'in rel,'ash.death')
    if 'RuinedHelmet'in rel:
        veto(dict(b['powers']).get('Strength')or 'RedSkull'in rel or rel&{'Shuriken','RainbowRing','ReptileTrinket'}or k&{'Flex','RuptureCard','PactOfPain','StampedeCard','HellraiserCard','LimitBreak'} or p&{PP,'FlexPotion','CultistPotion','Duplicator'},'helmet.strength')
    if 'UnceasingTop'in rel:
        veto(k&{'StampedeCard','HellraiserCard','Havoc','Pillage','Cinder','Cascade','FiendFire','SecondWind','SwordBoomerang','RipAndTear','Thrash','OneTwoPunchCard','InfernalBlade'}or p&{ATT,PP,'Duplicator'} or foe in (113,118) or any(['Spiral',1]in c['enchantments']for c in f['deck']),'empty.queue')
    if rel&{'GamePiece','RainbowRing'}:
        veto(k&{'HellraiserCard','StampedeCard','Havoc','Cascade','InfernalBlade'}or p&{ATT,PP,'Duplicator'},'power.relic')
    if 'StampedeCard'in k and 'auto.resume'in z:
        # Rust checks the full attack menu. The G3 EndTurn callback may
        # expose a selection before continuing the same enemy transition.
        z.discard('auto.resume')
        veto(foe in (105,113)or p&{ATT,PP}or BL in k or rel&{'GremlinHorn','RazorTooth'}or
             k&{'HellraiserCard','JugglingCard','JuggernautCard','ViciousCard'}or rel&{'RedSkull'}or 'FairyInABottle'in p,'auto.interrupt')
    if 'repeat.resume'in z:
        types=set()
        for c in f['deck']:
            if c['kind']in ('Injury','AscendersBane','Clumsy','PoorSleep'):continue
            if 'Duplicator'not in p and ('OneTwoPunchCard'not in k or c['card_type']!='Attack') and ['Spiral',1]not in c['enchantments']:continue
            try:types.add(math5.val(wide1.base(c))[0])
            except wide1.EXCEPTIONS:types.add(-1)
        plain={8,9,10,15,18,19,28,32,37,41,43,54,68,71,74,86,87,88,89,90,91,92,118,121,0,1,2,4,5,6,7,11,12,13,14,16,17,23,24,26,27,29,30,31,38,39,42,47,50,55,56,57,58,67,96,104,105,108,114,115,140,141,142}
        if types=={55} and not(rel&{'Kusarigama','IntimidatingHelmet','RazorTooth','CharonsAshes','UnceasingTop'}or
            'GremlinHorn'in rel and (n>1 or foe in (111,113,118))or k&{'StampedeCard','HellraiserCard','JugglingCard','InfernalBlade','JuggernautCard','Rebound','PanacheCard'}or p&{ATT,PP,'LiquidMemories'}):
            z.discard('repeat.resume')
        if types and types<=plain and foe not in (113,128) and not (foe==105 and types&{43,121})and not rel&{'GremlinHorn','OrnamentalFan','LetterOpener','JossPaper','RazorTooth','IntimidatingHelmet','Kusarigama','CharonsAshes','UnceasingTop'} and not (k&{'AshenStrike','PactsEnd','FeelNoPainCard','DarkEmbraceCard','HowlFromBeyond','ViciousCard','HellraiserCard','JugglingCard','JuggernautCard','StampedeCard','InfernalBlade','PanacheCard','Automation','ExpectAFight','Rebound'} or p&{ATT,PP,'LiquidMemories'}):
            if not (foe==105 and (k&{'RuptureCard','InfernoCard','JuggernautCard'}or rel&{'CentennialPuzzle'})) and not (types&{30,31} and (rel&{'CentennialPuzzle'}or k&{'InfernoCard','RuptureCard'}or p&HEALTH)):
                z.discard('repeat.resume')
            if types&{43,121} and (foe in (105,113,128,140)or rel&{'PenNib','Kusarigama','Shuriken','Kunai','MiniatureCannon'} or k&{'RageCard','Unmovable'} or ('Duplicator'in p and 'OneTwoPunchCard'in k)):z.add('repeat.volley')
            if types&{19} and k&{'Rebound','RageCard'}:z.add('repeat.choice')
    if 'Armaments'in k or 'BlessingOfTheForge'in p:
        z.discard('pending.Armaments')
        veto(k&{'InfernalBlade','JugglingCard','AggressionCard','ExpectAFight','SculptingStrike','HellraiserCard','PrimalForce'}or rel&{'RazorTooth'}or p&{PP,ATT,'LiquidMemories'} or
             any(c['enchantments']for c in f['deck']),'forge.alias')
        veto('Stomp'in k and foe==112,'forge.tangled')
    if 'FiendFire'in k:
        z.discard('pending.FiendFire')
        veto(k&{'HowlFromBeyond','FeelNoPainCard','DarkEmbraceCard','JuggernautCard','HellraiserCard','ExpectAFight','StampedeCard','JugglingCard','InfernalBlade','SecondWind','Unrelenting'}or p&{ATT,PP,'LiquidMemories'}or rel&{'JossPaper','CharonsAshes','GremlinHorn','UnceasingTop'}or foe in (105,113,118,128),'fiend.queue')
    if k&{'Cascade','Havoc'}or 'DistilledChaos'in p:
        z-={'pending.Havoc','pending.Cascade'}
        veto(foe in (113,128) or foe==105 and k&{'SwordBoomerang','RipAndTear','RageCard','FlameBarrierCard','InfernoCard'}or sum(c['kind']in ('Cascade','Havoc')for c in f['deck'])+pots.count('DistilledChaos')!=1 or
             k&{'DarkEmbraceCard','FeelNoPainCard','JugglingCard','ViciousCard','JuggernautCard','HowlFromBeyond','InfernalBlade','OneTwoPunchCard','SculptingStrike'}or
             any(c['enchantments'] and c['enchantments']!=[['Nimble',2]]and not marker(c)>0 for c in f['deck'])or
             rel&{'GremlinHorn','RazorTooth','CharonsAshes','JossPaper','UnceasingTop','Kusarigama','TuningFork','ReptileTrinket','OrnamentalFan','LetterOpener'}or p&{PP,ATT,'LiquidMemories','Duplicator','BlessingOfTheForge'},'queue.listeners')
        veto('Headbutt'in k and rel&{'PenNib','RuinedHelmet'}or
             k&{'Clash','Finesse'}or 'Havoc'in k and k&{'Cinder','SwordBoomerang','RipAndTear'} and k&{'AshenStrike','PactsEnd'},'queue.cross')
        if 'Cascade'in k:
            veto(b['energy']>3 or p&{'EnergyPotion','CureAll','RadiantTincture'} or rel&{'Candelabra','Chandelier','Bread','HappyFlower','ArtOfWar','IceCream','Nunchaku'}or k&{'Pyre','Outmaneuver'}or len(f['deck'])>18,'queue.energy')
    if foe==swarm8.SWARM:
        z.discard('roster.TwoTailedRat+TwoTailedRat+TwoTailedRat')
        veto(k&{'Havoc','Cascade','Thrash','InfernalBlade','JuggernautCard','HellraiserCard'}or
             p&{PP,ATT,'DistilledChaos'} or 'GremlinHorn'in rel,'swarm.nested')
        late='MercuryHourglass'in rel or 'InfernoCard'in k
        veto('PowderedDemise'in p or late and (k&{'CrimsonMantle','StampedeCard'}or rel&{'MercuryHourglass'}and 'InfernoCard'in k),'swarm.between')
        veto(k&{'Volley','Feed','JugglingCard','Mangle'}or rel&{'Kusarigama','ParryingShield'},'swarm.targets')
    if foe in MIX.values():
        z.discard('roster.'+'+'.join(math5.ids(b)))
        veto(k&{'InfernalBlade','HellraiserCard','Havoc','Cascade'}or rel&{'RazorTooth'}or p&{PP,ATT,'DistilledChaos'},'mix.slime')
        veto('DemonTongue'in rel or k&{'DarkEmbraceCard','HellraiserCard'}and 'JossPaper'in rel,'mix.grip')
    if 'GamblingChip'in rel:
        if b['phase']=='PlayerTurnStart' and b['turn']==1 and b['choice']and b['choice']['kind']=='DiscardFromHandAndDraw'and b['max_energy']==3 and not b['stars'] and not b['choice']['picked']:
            z-={'nonopening','resources','projection.47','relic.GamblingChip'}
        veto(rel&{'BloodVial','MercuryHourglass','VexingPuzzlebox','TuningFork','HappyFlower','Bread'}or p&{ATT,PP}or
             ('Akabeko'in rel and not dict(b['powers']).get('Vigor'))or ('Lantern'in rel and b['energy']<4)or
             ('Anchor'in rel and not b['block'])or ('FestivePopper'in rel and any(e['hp']<=9 for e in b['enemies'])),'chip.resume')
    if 'GamblersBrew'in p or 'GamblingChip'in rel:
        veto(p&{ATT,PP,'LiquidMemories','TouchOfInsanity'}or k&{'HellraiserCard','InfernalBlade','ExpectAFight','JugglingCard'}or rel&{'RazorTooth','ReptileTrinket','UnceasingTop'},'redraw.listener')
    if 'TouchOfInsanity'in p:
        veto(p&{ATT,PP,'LiquidMemories','BlessingOfTheForge'}or rel&{'ReptileTrinket','RazorTooth'}or 'TouchOfInsanity'in pots[1:]and pots[0]=='TouchOfInsanity'or
             k&{'AggressionCard','Armaments','JugglingCard','InfernalBlade','ExpectAFight','Stomp','SculptingStrike','PrimalForce','Havoc','Cascade','HellraiserCard'}or
             any(c['enchantments']for c in f['deck']) or foe==112,'touch.dynamic')
    if 'GigantificationPotion'in p:
        veto(k&{'InfernalBlade','Whirlwind','Volley','Thrash','PactsEnd','HellraiserCard'}or p&{ATT,PP},'triple.charge')
    if prev.veto(r):z.add('top.extract')
    if 'RazorTooth'in rel and 'Injury'in k:z.add('injury.upgrade')
    if 'Injury'in k and 'Armaments'in k:z.add('injury.upgrade')
    if foe in (111,118) and 'GremlinHorn'not in rel:z.discard('random.summon')
    if (BL in k or ATT in p) and foe not in (105,113,115,116,118,128,140,*MIX.values()) and not (rel&{'GremlinHorn','UnceasingTop'} or k&{'CrimsonMantle','RuptureCard'}):
        z.discard('fire.death')
    if 'GremlinHorn'not in rel:
        if foe==111:z.discard('death.reflect')
        if foe==113 and not (k&{'InfernoCard','StampedeCard','Havoc','Cascade','HellraiserCard'}or p&{PP,'DistilledChaos'} or rel&{'MercuryHourglass','StoneCalendar','Kusarigama'}):
            z.discard('death.reflect')
    if 'Fortifier'in p and not(k&{'BodySlam','RageCard','BarricadeCard','Entrench','JuggernautCard','Unmovable','StampedeCard','HellraiserCard'}or p&{PP,ATT}or pots.count('Fortifier')>1 or BL in k):
        z.discard('fortifier.large')
    if 'power.relic'in z and not (k&{'HellraiserCard','Havoc','Cascade'}or p&{PP,'Duplicator'}):
        z.discard('power.relic')
    if foe==113 and 0<=b['gold']<=65535:z.discard('wallet.byte')
    if sum(c['kind']=='Rampage'for c in f['deck'])>1 and not (k&{'Claw','OneTwoPunchCard','Havoc','Cascade','StampedeCard','HellraiserCard','AggressionCard','ExpectAFight','PrimalForce','JugglingCard','Armaments','SculptingStrike','InfernalBlade','SeekerStrike','Thrash'}or
        p&{PP,ATT,'DistilledChaos','TouchOfInsanity','LiquidMemories','BlessingOfTheForge','Duplicator','GamblersBrew','SoldiersStew'}or
        rel&{'RazorTooth','GamblingChip'}or any(c['enchantments']for c in f['deck']if c['kind']=='Rampage')):
        z-={'growth.slot','projection.123'}
    if 'exhaust.howl'in z and (BL in k or ATT in p) and not (
        k&{'HowlFromBeyond','Brand','DaggerThrow','FiendFire','BurningPact','Rebound','PanacheCard','Automation','JuggernautCard','StampedeCard','Uproar','PrimalForce','DrumOfBattleCard','RageCard'} or
        p&{'Ashwater','LiquidMemories','GlowwaterPotion'}or rel&{'UnceasingTop','GremlinHorn','JossPaper','Nunchaku','CharonsAshes','Kusarigama','IntimidatingHelmet'} or
        foe in (105,112,113,128,140)or any(c['kind']=='TrueGrit'and c['level'] for c in f['deck'])):
        z.discard('exhaust.howl')
    if 'clone.suspend'in z and not (k&{'Thrash','StampedeCard','HellraiserCard','Rampage','Claw','SculptingStrike','InfernalBlade','ExpectAFight','Havoc','Cascade','SeekerStrike','Rebound'} or
        rel&{'UnceasingTop','Kusarigama','GremlinHorn','RazorTooth','LetterOpener'} or p&{'LiquidMemories','DistilledChaos','TouchOfInsanity'}or foe in (105,113,128,140)):
        z.discard('clone.suspend')
    if foe in (106,109,119) and not(k&{'HelloWorldCard','PommelStrike','Pillage','UltimateStrike','StampedeCard','JugglingCard','Havoc','Cascade'}or rel&{'Nunchaku','GremlinHorn','Kusarigama','JossPaper','UnceasingTop','CentennialPuzzle','Pendulum'}or p&{'DistilledChaos','DropletOfPrecognition'}):
        z.discard('limit.strikeTickets')
    if 'StampedeCard'in k and foe not in (105,113,128,140) and not (p&{PP,ATT,'Duplicator','DistilledChaos','SoldiersStew','LiquidMemories'} or
        k&{'Havoc','Cascade','InfernalBlade','OneTwoPunchCard','HellraiserCard','JugglingCard','JuggernautCard','ViciousCard','ExpectAFight','Rebound','Automation','PanacheCard'} or
        rel&{'Kusarigama','GremlinHorn','RazorTooth','CharonsAshes','UnceasingTop','IntimidatingHelmet'}):
        if any(['Spiral',1]in c['enchantments']for c in f['deck']) and sum(c['kind']=='StampedeCard'for c in f['deck'])==1:
            z-={'auto.repeat','repeat.resume'}
        if sum(c['kind']=='StampedeCard'for c in f['deck'])==2 and not(k&{'Headbutt','DaggerThrow','NeowsFury','Thrash','Pillage','PommelStrike'}or
            any(['Spiral',1]in c['enchantments']for c in f['deck'])or 'CentennialPuzzle'in rel):
            z.discard('auto.multiple')
    if k&{'SwordBoomerang','RipAndTear'} and not (k&{'Thrash','InfernalBlade','OneTwoPunchCard','HellraiserCard'}or p&{ATT,PP,'Duplicator'}or rel&{'Kusarigama'}):
        z-={'nib.special','third.fork'}
    if 'UnceasingTop'in rel and not (k&{'StampedeCard','HellraiserCard','Havoc','Cascade','FiendFire','SecondWind','OneTwoPunchCard','InfernalBlade','JugglingCard'}or p&{ATT,PP,'Duplicator'}or foe in (105,113)or any(['Spiral',1]in c['enchantments']for c in f['deck'])):
        z.discard('empty.queue')
    if 'Pillage'in k and 'StampedeCard'in k and not (k&{'HellraiserCard','Havoc','Cascade'}or foe in (113,128,140)or p&{PP,ATT,'TouchOfInsanity'}or rel&{'GremlinHorn','PenNib','Kusarigama','UnceasingTop'}):
        z.discard('pending.draw-scale')
    if foe==113 and not (k&{'JuggernautCard','InfernoCard','ViciousCard','HellraiserCard','JugglingCard','Havoc','Cascade','OneTwoPunchCard','InfernalBlade','Volley','PanacheCard'}or p&{ATT,PP,'DistilledChaos','Duplicator'} or
        rel&{'Kusarigama','GremlinHorn','CharonsAshes','LetterOpener','UnceasingTop','JossPaper','ParryingShield'}):
        z-={'surprise.fork','death.secondary'}
        if 'StampedeCard'in k and not (rel&{'RedSkull','RazorTooth'} or 'FairyInABottle'in p or k&{'Headbutt','DaggerThrow','NeowsFury'}):
            z.discard('auto.interrupt')
    if foe==106 and 'FestivePopper'in rel and any(e['hp']>0 for e in b['enemies'])and all(0<=e['hp']<=e['max_hp'] for e in b['enemies']):
        z.discard('enemy.hp-at-start')
    if 'Permafrost'in rel and PP not in p and not k&{'JuggernautCard','HellraiserCard','JugglingCard'}:
        z.discard('frost.power')
    if foe in (111,118) and not rel&{'GremlinHorn'}:
        z.discard('demise.spawn')
    if 'ParryingShield'in rel and 'StampedeCard'in k and foe not in (105,113,115,116,118,128,140,*MIX.values()) and not (k&{'Feed','JuggernautCard','Headbutt','NeowsFury','DaggerThrow'}or PP in p or rel&{'MeatOnTheBone','GremlinHorn','UnceasingTop'}):
        z.discard('late.guard')
    if 'StampedeCard'in k and 'RedSkull'in rel and foe not in (105,113,128,140)and not (k&{'InfernalBlade','JugglingCard','JuggernautCard','ViciousCard','HellraiserCard','Havoc','Cascade'}or
        p&{PP,ATT,'FairyInABottle','DistilledChaos'}or rel&{'GremlinHorn','RazorTooth'}):z.discard('auto.interrupt')
    if sum(c['kind']=='StampedeCard'for c in f['deck'])==2 and not (k&{'Headbutt','DaggerThrow','NeowsFury','Pillage','Havoc','Cascade','InfernalBlade','HellraiserCard','OneTwoPunchCard','JuggernautCard','JugglingCard','ViciousCard','Thrash','Rebound'}or
        foe in (105,113,128,140) or p&{ATT,PP,'Duplicator','DistilledChaos','SoldiersStew','LiquidMemories'} or
        rel&{'Kusarigama','GremlinHorn','RazorTooth','UnceasingTop','CentennialPuzzle'} or any(['Spiral',1]in c['enchantments']for c in f['deck'])):
        z.discard('auto.multiple')
    if foe not in (105,113,128,140) and PP not in p:
        z.discard('pet.reaction')
        if (BL in k or ATT in p) and not (k&{'RageCard','JuggernautCard','Havoc','Cascade','HellraiserCard','OneTwoPunchCard','StampedeCard'} or rel&{'GremlinHorn','OrnamentalFan','RazorTooth','TungstenRod','BeatingRemnant'}or 'Duplicator'in p):
            z-={'nib.special','third.fork'}
            if not (k&{'Cinder','SecondWind','TrueGrit'}or rel&{'LetterOpener','ReptileTrinket'}or 'FairyInABottle'in p):z.discard('hp.ordered')
            if n==1 and foe not in (111,118)and not k&{'Cinder','TrueGrit'}:z.discard('kusa.continuation')
        if 'Kusarigama'in rel and not (k&{'Thrash','HellraiserCard','InfernalBlade','OneTwoPunchCard','JugglingCard','JuggernautCard'}or p&{ATT,'Duplicator'} or 'GremlinHorn'in rel):
            z.discard('kusa.continuation')
            if not 'Shuriken'in rel:z.discard('third.fork')
    if not (k&{'InfernoCard','CrimsonMantle','RuptureCard','SwordBoomerang','RipAndTear','HellraiserCard','StampedeCard'}or p&{ATT,PP}or BL in k or rel&{'CentennialPuzzle','RedSkull'}):
        z.discard('pending.injury-drain')
    if 'CentennialPuzzle'in rel and foe!=105 and not(k&{'Brand','HowlFromBeyond','Pillage','Cascade','Havoc','StampedeCard','Headbutt','DaggerThrow','Thrash','SwordBoomerang','RipAndTear','HellraiserCard','JuggernautCard','UnceasingTop'}or rel&{'GremlinHorn','UnceasingTop'} or p&{PP,ATT}or BL in k):
        z.discard('puzzle.trigger')
    if 'GremlinHorn'in rel and foe not in (105,113,128,140) and not (
       k&{'DarkEmbraceCard','StampedeCard','OneTwoPunchCard','Havoc','Cascade','InfernoCard','DaggerThrow','Pillage','Thrash','NeowsFury','JuggernautCard','JugglingCard','ViciousCard','PanacheCard','Automation','Rebound','Caltrops','FlameBarrierCard','HellraiserCard','FiendFire','Turbo','Strangle','SeekerStrike','Volley','HowlFromBeyond'} or
       rel&{'LetterOpener','BronzeScales','Kusarigama','ParryingShield','CharonsAshes','UnceasingTop','JossPaper','RazorTooth','UnsettlingLamp','MercuryHourglass','StoneCalendar'} or p&{'FirePotion','ExplosiveAmpoule','PotionShapedRock','PowderedDemise','LiquidBronze','Duplicator',ATT,PP,'DistilledChaos','LiquidMemories'}or BL in k or
       any(c['enchantments']for c in f['deck']) or 'Headbutt'in k and (k&{'RageCard'}or rel&{'OrnamentalFan','Shuriken','Kunai','Nunchaku','Pendulum','InkBottle'})):
        if foe!=111 or not(k&{'CrimsonMantle','BattleTrance'} or rel&{'Pendulum','Pocketwatch','IceCream','CentennialPuzzle'}):
            z.discard('horn.continuation')
    if fresh and not (k&{'JugglingCard','HellraiserCard','SculptingStrike','InfernalBlade'}or rel&{'RazorTooth'}):
        if fresh<={'Feed','HandOfGreed','SuckerPunch','Slice','GoForTheEyes','BeamCell','KnowThyPlace','IronWave','WahHammer','WahKi','WahBlast','Defy','Entrench','Putrefy'}and not(k&{'AggressionCard','JugglingCard','Armaments'}or foe in (105,113,128,140)or rel&{'GremlinHorn','RedSkull'}):
            z.discard('card.dynamic')
        if fresh<={'Rebound','Entrench','Outmaneuver'} and not (p&{ATT,PP}or k&{'JugglingCard','DingyDagger'}):
            z.discard('card.dynamic')
    if 'growth.second'in z and 'Rampage'in k and not (
       k&{'Claw','OneTwoPunchCard','Havoc','Cascade','StampedeCard','HellraiserCard','AggressionCard','ExpectAFight','PrimalForce','JugglingCard','Armaments','SculptingStrike','SeekerStrike','Thrash','Rebound'} or
       p&{PP,'DistilledChaos','TouchOfInsanity','LiquidMemories','BlessingOfTheForge','Duplicator','GamblersBrew','SoldiersStew'} or rel&{'RazorTooth','GamblingChip'} or
       any(c['enchantments']for c in f['deck']if c['kind']=='Rampage')):
        z-={'growth.second','growth.slot','projection.123'}
    if 'TheAbacus'in rel:
        veto(k&{'JuggernautCard','HellraiserCard','Havoc','Cascade','Pillage','InfernalBlade','StampedeCard','Automation'} or
             p&{PP,ATT,'DistilledChaos','GamblersBrew'}or rel&{'GamblingChip','UnceasingTop','Unmovable'},'shuffle.cross')
    if 'ScreamingFlagon'in rel:
        veto(k&{'StampedeCard','HellraiserCard','HowlFromBeyond','InfernoCard','TheBombCard'}or PP in p or foe in (113,128,140)or rel&{'GremlinHorn','UnceasingTop','StoneCalendar'},'empty.order')
    if k&{'Cinder','TrueGrit'}and not (k&{'HowlFromBeyond','SecondWind','FiendFire','HellraiserCard','JugglingCard','InfernalBlade','StampedeCard','Havoc','Cascade','JuggernautCard','Rebound','OneTwoPunchCard','BurningPact','Brand','SeekerStrike'} or
       p&{'Duplicator','DistilledChaos',PP,ATT,'LiquidMemories','TouchOfInsanity','Ashwater'}or rel&{'UnceasingTop','GremlinHorn','CharonsAshes','Kusarigama','BurningSticks','ReptileTrinket'}or foe in (105,113,128)):
        z-={'cinder.exhaust','exhaust.sweep'}
    if not (k&{'Havoc','Cascade','HellraiserCard','InfernalBlade','JuggernautCard','HowlFromBeyond','Thrash','DarkEmbraceCard','Rebound','Pillage','FiendFire'}or rel&{'JossPaper','CharonsAshes'}or p&{ATT,PP,'DistilledChaos','LiquidMemories'}):
        if 'StampedeCard'in k and 'GlowwaterPotion'in p:z.discard('glow.exhaust')
        if 'RuinedHelmet'in rel and 'StampedeCard'in k and not (dict(b['powers']).get('Strength')or rel&{'RedSkull','Shuriken','RainbowRing','ReptileTrinket'}or k&{'RuptureCard','LimitBreak'}or p&{'FlexPotion','CultistPotion','Duplicator'}):
            z.discard('helmet.strength')
        if 'Fortifier'in p and pots.count('Fortifier')==1 and not(k&{'BodySlam','BarricadeCard','Entrench','Unmovable'}or foe==105):z.discard('fortifier.large')
        if 'NotYet'in k and 'Feed'not in k and foe not in (113,128)and b['max_hp']<=116 and 'GremlinHorn'not in rel:z.discard('health.fatal')
    if foe in (115,116) and not (k&{'Caltrops','FlameBarrierCard','InfernoCard','StampedeCard','RuptureCard','JuggernautCard'}or rel&{'Wuppy','BronzeScales','GremlinHorn','CentennialPuzzle'} or p&{'LiquidBronze',PP}):z.discard('injury.grip')
    if 'Bread'in rel and not b['choice']and not b['stars']and 2<=b['energy']<=6 and b['max_energy']==3:z.discard('resources')
    if 'HellraiserCard'in k and 'ExpectAFight'in k and not(k&{'JugglingCard','AggressionCard','PommelStrike','Pillage','UltimateStrike'}or rel&{'GremlinHorn','RazorTooth','JossPaper'} or any(c['enchantments']for c in f['deck']) or p&{PP,ATT} or BL in k):
        z.discard('discount.transform')
    if 'SoldiersStew'in p and pots.count('SoldiersStew')==1 and not (k&{'Cascade','Havoc','StampedeCard','HellraiserCard','Rebound','ExpectAFight','SculptingStrike','Pillage','UltimateStrike','JugglingCard','InfernalBlade','OneTwoPunchCard','JuggernautCard','PanacheCard','Automation','AggressionCard','Armaments'}or
         p&{ATT,PP,'Duplicator','LiquidMemories','DistilledChaos','TouchOfInsanity'}or rel&{'RazorTooth','JossPaper','GremlinHorn','LetterOpener','OrnamentalFan','Kusarigama','RuinedHelmet','Nunchaku','UnceasingTop'}or
         foe in (105,113,128,140)or any(c['enchantments']for c in f['deck'])):
        if all(c['kind']in ('StrikeIronclad','TwinStrike','PommelStrike','PerfectedStrike','SetupStrikeCard','AshenStrike')for c in f['deck']if int(c['tags'][9:-1])&1):
            z.discard('stew.strike')
    if k&{'LightningRod','BallLightning','ColdSnap','Chill','Coolheaded','TeslaCoil','CompileDriver'}:
        lightning=k&{'LightningRod','BallLightning'}
        if lightning:
            veto(k&{'ColdSnap','Chill','Coolheaded','HowlFromBeyond','StampedeCard','InfernoCard','CrimsonMantle','TheBombCard','Strangle','PanacheCard','JuggernautCard'}or
                rel&{'GremlinHorn','ParryingShield','Kusarigama','StoneCalendar','MercuryHourglass','UnceasingTop','UnsettlingLamp','MeatOnTheBone'}or
                foe in (111,113,118,128,140)or 'PowderedDemise'in p,'orb.death')
        if {'ColdSnap','BallLightning'}<=k and not (k&{'Chill','Coolheaded','LightningRod','TeslaCoil','CompileDriver','HowlFromBeyond','StampedeCard','InfernoCard','CrimsonMantle','TheBombCard','Strangle','PanacheCard','JuggernautCard','RageCard','SeekerStrike','SerratedArrowsCard'} or
             rel&{'GremlinHorn','ParryingShield','Kusarigama','StoneCalendar','MercuryHourglass','UnceasingTop','UnsettlingLamp','MeatOnTheBone','OrnamentalFan'} or foe in (105,111,113,118,119,128,140) or 'PowderedDemise'in p):
            z.discard('orb.death')
        if k&{'ColdSnap','Chill','Coolheaded'}:
            veto(k&{'JuggernautCard','Automation'}or foe==140 or rel&{'ParryingShield'},'orb.cross')
    if 'TouchOfInsanity'in p and pots.count('TouchOfInsanity')==1 and not(
       p&{ATT,PP,'LiquidMemories','BlessingOfTheForge','DistilledChaos'}or rel&{'RazorTooth','GhostSeed'}or
       k&{'AggressionCard','Armaments','JugglingCard','InfernalBlade','ExpectAFight','SculptingStrike','PrimalForce','Havoc','Cascade','HellraiserCard','DingyDagger','StampedeCard'}or foe==112):
        z.discard('touch.dynamic')
    if ('GamblersBrew'in p or 'GamblingChip'in rel)and not (
       p&{ATT,PP,'LiquidMemories','TouchOfInsanity'}or k&{'HellraiserCard','InfernalBlade','JugglingCard','Havoc','Cascade'}or
       rel&{'RazorTooth','UnceasingTop','VexingPuzzlebox'}):
        z.discard('redraw.listener')
    if 'UnceasingTop'in rel and not (k&{'StampedeCard','HellraiserCard','Havoc','Cascade','FiendFire','SecondWind','OneTwoPunchCard','InfernalBlade','JugglingCard','Pillage','Thrash','RipAndTear','SwordBoomerang','Cinder'}or p&{ATT,PP,'Duplicator','DistilledChaos'}or foe in (105,113,128,140)):
        z.discard('empty.queue')
    if 'FiendFire'in k and not (k&{'HowlFromBeyond','FeelNoPainCard','DarkEmbraceCard','JuggernautCard','HellraiserCard','StampedeCard','JugglingCard','InfernalBlade','SecondWind','Unrelenting','RageCard','InfernoCard','RuptureCard'}or p&{ATT,PP,'LiquidMemories','Duplicator','DistilledChaos'}or rel&{'JossPaper','CharonsAshes','GremlinHorn','UnceasingTop','RedSkull','CentennialPuzzle'}or foe in (105,113,118,128)):
        z.discard('fiend.queue')
    if 'DeathMarch'in k:
        veto(k&{'Clarity','StampedeCard','CrimsonMantle','TheBombCard','Pillage','Automation','HellraiserCard','InfernoCard','SeekerStrike'}or
             p&{'GamblersBrew','BottledPotential','ClarityPotion'}or rel&{'GamblingChip','GremlinHorn','UnceasingTop','CentennialPuzzle','UnsettlingLamp','JossPaper'},'march.draw')
    if 'Glitterstream'in k:
        veto(k&{'JuggernautCard','Unmovable'} or rel&{'Vambrace','SturdyClamp'} or p&{'Fortifier'},'glitter.mod')
    if 'PhotonCut'in k:
        veto(k&{'Rebound','SeekerStrike','Strangle','PanacheCard','RageCard','JuggernautCard','TheBombCard','ExpectAFight','Headbutt','Thrash','Tempo','OneTwoPunchCard'} or
             p&{'LiquidMemories','TouchOfInsanity'}or foe in (105,111,113,118,128,140) or rel&{'Kusarigama','OrnamentalFan','GremlinHorn','RazorTooth','UnceasingTop','Shuriken','Kunai','Nunchaku','RainbowRing','UnsettlingLamp'}or
             any(c['enchantments']for c in f['deck']if c['kind']=='PhotonCut'),'photon.order')
    if 'DeathsDoor'in k:veto(k&{'BlossomShot','JuggernautCard','Entrench'}or foe==119,'door.order')
    if 'Recall'in k:veto(k&{'BlossomShot','HobblingShot','RainShot','HeavyShot'} or any(int(c['tags'][9:-1])&256 for c in f['deck']),'arrow.recall')
    if 'Growth'in k:veto(k&{'Sadness','MourningBlow','SorrowfulStrike','Vitriol'},'sadness.grow')
    if k&{'Snakebite','PoisonedStab','BlightStrike','DebilitateCard'}:
        veto(foe in (111,113,118,119,120,121,122,123,128,140) or 'GremlinHorn'in rel or
             k&{'Thrash','Strangle','TheBombCard','LightningRod','BallLightning','HellraiserCard'},'affliction.stack')
        if 'DebilitateCard'in k:
            veto(any(c['kind']in ('Shockwave','Clothesline','Uppercut','SuckerPunch','GoForTheEyes','KnowThyPlace','Defy','Putrefy','Intimidate','Disarm','Neutralize','Thunderclap','WhistleCard')for c in f['deck'])or
                 p&{'WeakPotion','ShacklingPotion','BeetleJuice'} or 'RedMask'in rel,'debil.intent')
    if k&{'BlossomShot','RainShot','HeavyShot','HobblingShot','Omnislice'}:
        veto(foe in (111,113,118,128,140)or k&{'SerratedArrowsCard','ChoReady','Recall','ViciousCard','HellraiserCard','PanacheCard','Strangle','Thrash','Pillage'}or rel&{'GremlinHorn','Akabeko'}or 'GigantificationPotion'in p,'shot.cross')
        if k&{'Omnislice','RainShot'}:veto(foe in (105,119,127),'splash.cap')
        if 'BlossomShot'in k:veto(k&{'Glitterstream','FeelNoPainCard','JuggernautCard','RageCard','FiendFire','SecondWind','Entrench','Fisticuffs'}or foe==119,'stretch.trigger')
    return sorted(z)
def admit8(r,f,a,u):
    reasons=gate_public(r,f,a)
    if reasons:return reasons,None
    t=restored(r,f)
    try:
        g=Game8(t)
        if g.count[40]or g.count[99]or 'DistilledChaos'in r['pots']:
            if u.call(g,'testqueue',g.init)!=['1']:return ['queue.recipe'],None
        if g.pp or g.count[49]:
            if u.call(g,'testforce',g.init)!=['1']:return ['force.unavailable'],None
        if g.gen:fullpool(u,g)
        if g.pp:poolcheck(u,g)
        assert u.call(g,'identity',g.init)==['combat-math/6/v0.113.0']
        return [],g
    except wide1.EXCEPTIONS as ex:
        frame=traceback.extract_tb(ex.__traceback__)[-1]
        return ['bind8.'+Path(frame.filename).stem+'.'+str(frame.lineno)],None
def scan(tag,run,kind):
    bind8()
    gates,memory=sources()
    counts=Counter();loss=Counter();examples=Counter();rows=[];fails=[]
    with worker8(tag)as u:
        for j,((r,f),a)in enumerate(zip(frames(),gates,strict=True)):
            v=dict(key=key(r),rank=r['rank'],room=r['room'],previous=not a['seven'],static=False,menu=False,quote=False)
            rows.append(v)
            try:
                bars,g=admit8(r,f,a,u);v['blocks']=bars
                if g:
                    v.update(static=True,classes=len(g.data))
                    menu=compare8(g,g.init,u,f)
                    v.update(menu=True,menukey=sha(raw(sorted(menu.items()))),legal=len(menu))
                    if kind=='quote':
                        q,mass=u.plan(g,g.init,2)
                        if 'path'not in q:v['blocks']=['no.quote']
                        else:
                            assert q['path'][0]in menu
                            v.update(quote=True,path=q['path'],ns=q['ns'],edges=q['edges'])
                    elif kind!='base':raise RuntimeError(kind)
            except Exception as ex:
                info=traceback.format_exc()[-1600:]
                if len(fails)<40:print('FAIL',r['rank'],v['previous'],info[-135:])
                fails.append(dict(rank=r['rank'],error=info))
                v.update(blocks=['fault.'+type(ex).__name__])
                if u.p.poll() is not None:u.__init__(tag)
            if v['previous']and not v['menu']:loss.update(v['blocks'])
            if v['menu']:counts[r['room'],v['previous']]+=1
            if v['static']and not v['menu']:examples.update(v['blocks'])
            if j%2048==2047:print('scan',j+1,counts,timestamp(),flush=True)
    print('loss',loss,'errors',examples,len(fails),flush=True)
    save('scan/'+run+'.gz',dict(tag=tag,stamp=timestamp(),rows=rows,fails=fails))
if __name__=='__main__':scan(*sys.argv[1:])
