"""Legal diagnostic controls from the upstream development namespace only."""
from scope8 import *
import risk7
def cases(batch):
    if batch=='card':
        for name in ('GoForTheEyes','BeamCell','SporeMind','Feed','Rebound','Automation','NotYet','Entrench','DaggerSpray','PanacheCard','Outmaneuver','Volley'):
            plus=['','+'] if name not in ('SporeMind',)else ['']
            for suffix in plus:
                yield name+suffix,[name+suffix],[name],[],[]
        yield 'eyes-defense',['GoForTheEyes'],['GoForTheEyes'],[],[]
        yield 'eyes-attack',['GoForTheEyes'],['GoForTheEyes'],[],[]
        yield 'beam-artifact',['BeamCell'],['BeamCell'],[],[]
        yield 'ret-shuffle',['Rebound','PommelStrike'],['Rebound','PommelStrike',0,0],[],[]
        yield 'next',['Outmaneuver'],['Outmaneuver',0],[],[]
        yield 'cycle',['Automation'],['Automation',0,0],[],[]
    elif batch=='relic':
        for name in ('BeatingRemnant','TungstenRod','SelfFormingClay','CloakClasp','DemonTongue'):
            yield name+'-1',['Hemokinesis','Bloodletting'],['Hemokinesis','Bloodletting',0,0],[],[]
            yield name+'-2',[],[0,0,0,0],[],[]
        yield 'BeatingRemnant-3',['Offering','Offering'],['Offering','Offering',0,0],[],[]
        yield 'SturdyClamp',['ShrugItOff+','ShrugItOff+'],['ShrugItOff','ShrugItOff',0],[],[]
        yield 'RainbowRing',['FeelNoPainCard'],['FeelNoPainCard','StrikeIronclad','DefendIronclad',0],[],[]
        yield 'GamePiece',['FeelNoPainCard'],['FeelNoPainCard'],[],[]
        yield 'RuinedHelmet',['Inflame','Inflame'],['Inflame','Inflame',0],[],[]
        yield 'CharonsAshes',['Shockwave'],['Shockwave',0],[],['AscendersBane']
        yield 'UnceasingTop',['Anger','Anger','Anger'],['Anger','Anger','Anger','DefendIronclad','StrikeIronclad'],[],[]
    elif batch=='forced':
        for name in ('Stomp','NeowsFury','Headbutt','DaggerThrow','Whirlwind','BodySlam','Hemokinesis','Breakthrough','SwordBoomerang','PommelStrike'):
            for level in ('','+'):
                choice=name in ('NeowsFury','Headbutt','DaggerThrow')
                yield 'post-'+name+level,['StampedeCard+',name+level],['StampedeCard','DefendIronclad','DefendIronclad',0]+([-1]if choice else []),[],[name]
        for name in ('Anger','PommelStrike','MoltenFist','Hemokinesis','Breakthrough','Stomp','SetupStrikeCard','Rampage','BodySlam','ShrugItOff'):
            yield 'duplicate-'+name,[name],['Duplicator',name],['Duplicator'],[]
        yield 'draw-cap',['PommelStrike+','BattleTrance+'],['SwiftPotion','Duplicator','PommelStrike'],['SwiftPotion','Duplicator'],[]
    elif batch=='offer':
        for lv in ('','+'):
            for i in range(3):
                yield 'seek-'+str(i)+lv,['SeekerStrike'+lv,'PommelStrike'],['SeekerStrike',-1,0,0],[],[]
            yield 'empty-'+lv,['Restlessness'+lv],['DefendIronclad','DefendIronclad','StrikeIronclad','StrikeIronclad','Restlessness'],[],[]
            for n in [2,3,4]:
                yield 'speed-'+lv+str(n),['Ftl'+lv],(['DefendIronclad']*2+['StrikeIronclad']*2)[:n]+['Ftl'],[],[]
    elif batch=='recycle':
        for k in ('','+'):
            yield 'void-'+k,['Turbo'+k],['Turbo',0],[],[]
            yield 'momentum-'+k,['MomentumStrike'+k],['MomentumStrike',0],[],[]
            yield 'void-draw-'+k,['Turbo'+k,'PommelStrike+'],['Turbo','PommelStrike'],[],[]
    elif batch=='late':
        for lv in ('','+'):
            for name in ['MomentumStrike','Turbo']:
                yield 'late-'+name+lv,[name+lv],[name,0,0,0],[],[]
            yield 'strangle-'+lv,['Strangle'+lv,'Strangle','Anger'],['Strangle','DefendIronclad','Strangle','Anger',0],[],[]
            yield 'block-'+lv,['Strangle'+lv],['Strangle','DefendIronclad','StrikeIronclad',0],[],[]
    elif batch=='venom':
        for lv in ('','+'):
            for e in ['MAWLER_NORMAL','CORPSE_SLUGS_NORMAL','CUBEX_CONSTRUCT_NORMAL','SLIMES_NORMAL']:
                for n in ['Snakebite','PoisonedStab','BlightStrike','DebilitateCard']:
                    yield e+'-'+n+lv,[n+lv],[n,0,0,0],[],[]
            for n in ['Snakebite','PoisonedStab','BlightStrike','DebilitateCard']:
                yield 'MAWLER_NORMAL-stack-'+n+lv,[n+lv,n+lv],[n,n,0,0],[],[]
            yield 'NIBBITS_WEAK-shield-'+lv,['BlightStrike'+lv],[0,0,'BlightStrike'],[],[]
            yield 'SEAPUNK_WEAK-shield-'+lv,['BlightStrike'+lv],[0,0,0,'BlightStrike'],[],[]
            yield 'CORPSE_SLUGS_NORMAL-death-'+lv,['BlightStrike'+lv]*2,['BlightStrike','BlightStrike',0,0,0],[],[]
            yield 'MAWLER_NORMAL-hold-'+lv,['Snakebite'+lv],[0,'Snakebite',0,0],[],[]
            yield 'MAWLER_NORMAL-vul-'+lv,['DebilitateCard'+lv],['Bash','DebilitateCard','StrikeIronclad',0,0,0],[],[]
            yield 'MAWLER_NORMAL-press-'+lv,['DebilitateCard'+lv],['DebilitateCard','Bash','StrikeIronclad',0,0],[],[]
    elif batch=='march43':
        for lv in ('','+'):
            for n in ['Recall','Growth','WahSweep','Glitterstream','RhythmStrike','DeathMarch']:
                yield 'base-'+n+lv,[n+lv],[n,0,0],[],[]
            for n in ['DexterityPotion','BlockPotion']:
                yield 'bank-'+n+lv,['Glitterstream'+lv],[n,'Glitterstream',0,0],[n],[]
            for n in ['WahKi','WahCho','ChoReady']:
                yield 'music-'+n+lv,['RhythmStrike'+lv,n],[n,'RhythmStrike'],[],[]
            for n in ['WahCho','WahKi']:
                yield 'chord-'+n+lv,['RhythmStrike'+lv,n,'WahCho'],['WahCho',n,'RhythmStrike'],[],[]
            for card in ['BattleTrance+','PommelStrike+','ShrugItOff']:
                yield 'effect-'+card+lv,['DeathMarch'+lv,card],[card.rstrip('+'),'DeathMarch'],[],[]
            yield 'top-'+lv,['DeathMarch'+lv,'Headbutt','PommelStrike+'],['DefendIronclad','Headbutt','PommelStrike','DeathMarch'],[],[]
            yield 'ten-'+lv,['DeathMarch'+lv,'BattleTrance+'],['SwiftPotion','BattleTrance','DeathMarch'],['SwiftPotion'],[]
            yield 'across-'+lv,['DeathMarch'+lv,'BattleTrance+'],['BattleTrance','DeathMarch'],[],[]
    elif batch=='orbs':
        for lv in ('','+'):
            for enc in ('MAWLER_NORMAL','CORPSE_SLUGS_NORMAL','SLIMES_NORMAL'):
                for first,second in (('BallLightning','ColdSnap'),('ColdSnap','BallLightning')):
                    yield enc+'-mix-'+first+lv,[first+lv,second+lv],[first,second,0,0,0],[],[]
                for c in ('Chill','LightningRod','Coolheaded','ColdSnap','BallLightning'):
                    yield enc+'-'+c+lv,[c+lv]*2,[c,c,0,0,0],[],[]
                for c in ('CompileDriver','TeslaCoil'):
                    for prefix in ([],['BallLightning'],['Chill']):
                        yield enc+'-'+c+lv+str(prefix),prefix+[c+lv],prefix+[c,0],[],[]
    elif batch=='stew':
        for k in ('','+'):
            for name in ('SetupStrikeCard','PommelStrike','PerfectedStrike','TwinStrike','AshenStrike'):
                for r in ('Kunai','Shuriken','Vajra'):
                    yield r+'-'+name+k,[name+k],['SoldiersStew','StrikeIronclad',name,0,0],['SoldiersStew'],[]
    elif batch=='cross38':
        for card in ('TrueGrit','Cinder'):
            for lv in ('','+'):
                yield 'refill-'+card+lv,['DarkEmbraceCard+',card+lv],['DarkEmbraceCard',card]+([-1]if lv and card=='TrueGrit'else [])+[0],[],[]
                yield 'plain-'+card+lv,[card+lv],[card]+([-1]if lv and card=='TrueGrit'else [])+[0],[],[]
        for p in ('BlockPotion','DexterityPotion'):
            for c in ('PommelStrike','ShrugItOff'):
                yield 'TheAbacus-'+p+c,[c+'+'],[p,'StrikeIronclad',c,0,0,0],[p],[]
        for n in (2,3,4):
            yield 'ScreamingFlagon-'+str(n),[],['DefendIronclad']*2+['StrikeIronclad']*(n-2)+[0,0],[],[]
    elif batch=='boutique':
        for name in ('ChemicalX','MysticLighter','RingingTriangle','WingCharm','MiniatureTent','RoyalStamp','LavaLamp','GhostSeed','GnarledHammer','MummifiedHand','BurningSticks'):
            for n in range(2):
                pre=['DefendIronclad','DefendIronclad','StrikeIronclad'] if n else []
                if name=='ChemicalX':
                    yield name+'-'+str(n),['Whirlwind'],pre+['Whirlwind',0,0],['BlockPotion'],[]
                elif name=='BurningSticks':
                    yield name+'-'+str(n),['Impervious'+'+'*n]*2,['Impervious','Impervious',0,0],[],[]
                else:
                    yield name+'-'+str(n),[],pre+[0,0,0],[],[]
    elif batch=='allies':
        for name in ('WahCho','WahKi','LeadingStrike','Feed','WahBlast','WahTouch','KiWhip','Backstab','SuckerPunch','CelestialMight','SweepingBeam'):
            for k in ('','+'):
                yield 'post-'+name+k,['StampedeCard+',name+k],['StampedeCard','DefendIronclad','DefendIronclad',0],[],[name]
    elif batch=='guests':
        for name in CARD8[45:54]:
            for k in ['', '+']:
                yield 'normal-'+name+k,[name+k],[name,0,0],[],[]
        for k in ('','+'):
            for v in ('ChoReady','WahKi','KiWhip'):
                yield 'melody-'+v+k,[v,'WahBlast'+k],['EnergyPotion',v,'WahBlast',0],['EnergyPotion'],[]
            yield 'leave-Defy'+k,['Defy'+k],[0,0],[],['Defy']
            yield 'feed-'+k,['FeedingFrenzyCard'+k],['FeedingFrenzyCard','StrikeIronclad',0,0],[],[]
            yield 'block-Putrefy'+k,['Putrefy'+k],['Putrefy',0],[],[]
    elif batch=='visitor':
        for name in CARD8[14:37]:
            for k in ['', '+']:
                yield 'visit-'+name+k,[name+k],[name,0,0],[],[]
        for name in ['Restlessness','Reap','Defile','Fear']:
            yield 'leave-'+name,[name],[0,0],['BlockPotion'],[name]
    elif batch=='cross':
        for name in ['Unrelenting','RageCard']:
            for k in ('','+'):
                yield 'volley-'+name+k,[name,'Volley'+k],[name,'Volley'],[],[]
                yield 'volley-low-'+name+k,[name,'Volley'+k],[name,'Volley'],['BlockPotion'],[]
        for name in ['PerfectedStrike','Rampage','Bully','IronWave','Anger','RageCard']:
            yield 'fold-'+name,['Thrash+',name],(['RageCard']if name=='RageCard'else [])+['Thrash',0],[],[name]if name!='RageCard'else []
        for name in ['DemonFormCard','StampedeCard','Thrash']:
            yield 'forge-'+name,[name],['BlessingOfTheForge',name,0],['BlessingOfTheForge'],[]
    elif batch=='again':
        for name in ('Inflame','Impervious','Bloodletting','EvilEye','BattleTrance','RageCard','Taunt','InfernoCard','Tremble','SwordBoomerang','CrimsonMantle','Mangle','TearAsunder','FlameBarrierCard','StoneArmor','DemonFormCard','Pyre','RuptureCard','Caltrops'):
            yield 'duplicate-'+name,[name],['Duplicator',name,0],['Duplicator'],[]
        for i in (1,2,3):
            yield 'duplicate-head'+str(i),['Headbutt'],['EnergyPotion']+['DefendIronclad']*i+['Duplicator','Headbutt']+[-1]*(i-1),['EnergyPotion','Duplicator'],[]
    elif batch=='queue':
        yield 'fists-dex',['Fisticuffs'],['DexterityPotion','Fisticuffs'],['DexterityPotion'],[]
        for name in ('Armaments','FiendFire','Cascade','Havoc'):
            for lv in ['','+']:
                for companion in ['PommelStrike','Inflame','Stomp']:
                    yield 'queue-'+name+lv+'-'+companion,[name+lv,companion],[name]+([-1]if name=='Armaments'and not lv else []),['BlockPotion'],[]
        for name in ('BlessingOfTheForge','DistilledChaos'):
            for companion in ['PommelStrike','Inflame','TwinStrike']:
                yield name+'-'+companion,[companion],[name,0],[name],[companion]
    elif batch=='herd':
        for name in ('SwordBoomerang','StrikeIronclad','Hemokinesis','Breakthrough','Anger','Thunderclap','MoltenFist'):
            for n in (1,2):
                for decks in (1,2):
                    yield 'herd-'+name+str(n)+'-'+str(decks),['StampedeCard+']*n+[name]*decks,['StampedeCard']*n+[0,0],[],[]
    elif batch=='juggle':
        for name in ('Headbutt','Cinder','NeowsFury','PommelStrike','SwordBoomerang','Pillage','DaggerThrow','Uppercut','Thunderclap'):
            for lv in ('','+'):
                for n in (1,2):
                    extra=['ViciousCard+'] if name in ('Uppercut','Thunderclap')else []
                    yield 'copy-'+name+lv+'-'+str(n),['JugglingCard+',name+lv]+extra,['EnergyPotion','JugglingCard']+(['ViciousCard']if extra else [])+['StrikeIronclad']*n+[name]+([-1]if name in ['Headbutt','NeowsFury','DaggerThrow']else []),['EnergyPotion'],[]
    elif batch=='touchdown':
        for name in ['GamePiece','RainbowRing']:
            for power in ('StampedeCard','Inflame','FlameBarrierCard'):
                yield name+'-'+power,[power,'Anger'],[power,'DefendIronclad',0,0],[],[]
        for name in ['Fortifier','FortifierGuard']:
            for card in ('DefendIronclad','Impervious','ShrugItOff','FlameBarrierCard'):
                yield name+'-'+card,[card]if card!='DefendIronclad'else [],[card,'Fortifier','StrikeIronclad',0,0],['Fortifier'],[]
        for enc in ['LIVING_FOG_NORMAL','GREMLIN_MERC_NORMAL']:
            for n in [2,3,4]:
                yield enc+'-'+str(n),['FlameBarrierCard+']*2,['LiquidBronze']+[0]*n+['FlameBarrierCard',0,0],['LiquidBronze'],[]
    elif batch=='listener':yield from risk7.risks()
    else:raise KeyError(batch)
def run(tag,label,batch):
    preflight();bind8()
    p=Probe('g3');rows=[];fails=[]
    make=risk7.case
    risk7.Game7=Game8;risk7.compare7=compare8;risk7.edge7=edge8
    if batch in ('venom','march43','orbs','juggle','touchdown','forced','cross','visitor','offer','late','recycle','guests'):
        probe_domain=risk7.domain('diagnostic')[:140]
        risk7.domain=lambda k:probe_domain
    try:
        for args in cases(batch):
            title=args[0]
            enc={'eyes-attack':'MAWLER_NORMAL','beam-artifact':'CUBEX_CONSTRUCT_NORMAL'}.get(title)
            def prepare(sd,e,a):
                x=make(sd,enc or ('MAWLER_NORMAL'if title.endswith('-2')or title.endswith('-3') or batch in ('cross','visitor','offer','late','guests')else e),a)
                if batch=='venom':
                    x=make(sd,title.split('-')[0],a)
                    x['control']['remove']=[8,7,6,4,3,2]
                    if '-shield-' in title:x['control']['remove']=[9,8,7,6,4,3,2]
                if batch=='march43':
                    x=make(sd,'MAWLER_NORMAL',a)
                    if title.startswith('chord-'):x['control']['remove']=[9,8,7,4,3,2]
                    if title.startswith(('across-','top-')):x['control']['remove']=[9,8,7,6,5,4,3,2] if title.startswith('across-')else [9,8,7,6,4,3,2,1]
                if batch=='orbs':
                    x=make(sd,title.split('-')[0],a)
                    x['control']['remove']=[9,8,7,6,4,3,2]
                if batch=='stew':
                    x=make(sd,'MAWLER_NORMAL',a)
                    x['control']['relics']=[title.split('-')[0]]
                if batch=='cross38':
                    x=make(sd,'MAWLER_NORMAL',a)
                    if title.startswith('refill-'):x['control']['remove']=[9,8,7,6,5,4,3,2]
                    if title.startswith('TheAbacus-'):x['control'].update(remove=[9,8,7,6,4,3,2],relics=['TheAbacus'])
                    if title.startswith('ScreamingFlagon-'):x['control'].update(remove=[9,8,7,4,3,2],relics=['ScreamingFlagon'])
                if batch=='herd':
                    x=make(sd,'MAWLER_NORMAL',a);x['control']['remove']=list(range(9,-1,-1))
                if batch=='juggle':
                    x=make(sd,'MAWLER_NORMAL',a);x['control']['remove']=[9,8,7,6,5,4,3]
                    if 'Uppercut'in title:x['control']['relics']=['Lantern']
                if batch=='touchdown':
                    name=title.split('-')[0]
                    if '_NORMAL'in name:x=make(sd,name,a)
                    elif name.startswith('Fortifier'):x=make(sd,'TOADPOLES_WEAK',a)
                    else:x['control']['relics']=[name]
                    if name=='FortifierGuard':x['control']['relics']=['Anchor']
                if title.startswith('post-'):x['control']['remove']=[9,4,3,2,1,0]
                if batch=='recycle':x['control']['remove']=[9,8,7,6,5,4,3,2][:7+int('draw-'in title)]
                if title.startswith('block-'):x=make(sd,'CUBEX_CONSTRUCT_NORMAL',a)
                if title.startswith('empty-') or title.startswith('speed-'):x['control']['remove']=[9,4,3]
                if batch in ('relic','boutique'):x['control']['relics']=[title.split('-')[0]]
                return x
            risk7.case=prepare
            with worker8(tag)as u:
                try:
                    prefix=[]
                    def probe(**kw):
                        if kw.get('init'):prefix.clear()
                        f,=p(**kw)
                        if batch=='boutique' and kw.get('init'):
                            while f['detail'][0].startswith('EnchantDeckCard'):
                                assert len(prefix)<4
                                prefix.append(0);f,=p(actions=[0])
                        return [f]
                    out=risk7.execute(probe,u,*args)
                    if prefix:out['enchant_prefix']=prefix
                    obs=out['frames'][-1].get('board',{})
                    rows.append(out)
                    print(title,obs.get('powers',[]),[v['powers']for v in obs.get('enemies',[])])
                except Exception as e:
                    ctx=e.__traceback__.tb_next.tb_frame.f_locals
                    z=dict(name=title,error=traceback.format_exc()[-1200:],**{k:ctx[k]for k in ('inp','tape','frames','i','j','a')if k in ctx})
                    fails.append(z);print('fail',title,z['error'].splitlines()[-1][:145])
    finally:p.close()
    save('fixture/'+label+'.gz',dict(tag=tag,ok=rows,failed=fails))
    print('matched',len(rows),'failed',len(fails))
if __name__=='__main__':run(*sys.argv[1:])
