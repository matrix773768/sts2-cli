"""Explicit public adapter. The solver only receives the integer table and the current state."""
from ctx8 import *
from collections import defaultdict
import wire7,wire6,extend_ss,fixed_s5,swarm8
ITEMS8={k:30+i for i,k in enumerate('FlexPotion FyshOil HeartOfIron StableSerum PotionOfBinding Fortifier BloodPotion PotionShapedRock RegenPotion PowderedDemise LuckyTonic GlowwaterPotion BlessingOfTheForge DistilledChaos GamblersBrew TouchOfInsanity GigantificationPotion ShacklingPotion BeetleJuice BottledPotential FruitJuice'.split())}
HEALTH={'FruitJuice','BloodPotion','RegenPotion','FairyInABottle'}
CARD8='SporeMind Automation PanacheCard Rebound Feed NotYet Outmaneuver DaggerSpray BeamCell GoForTheEyes Entrench Volley ThrummingHatchet TheBombCard HandOfGreed Restlessness Defile Reap LeadingStrike SuckerPunch Slice Fear Backstab Hegemony CelestialMight WahCho WahHammer WahKi SweepingBeam KnowThyPlace GunkUp CollisionCourse MourningBlow SorrowfulStrike Vitriol Ftl SerratedArrowsCard Shiv Debris Sadness SeekerStrike MomentumStrike Turbo Void Strangle FeedingFrenzyCard ChoReady Defy Putrefy WahTouch KiWhip BowSmack WahBlast Ricochet LightningRod Chill BallLightning ColdSnap Coolheaded TeslaCoil CompileDriver Recall Growth WahSweep RhythmStrike Glitterstream DeathMarch Snakebite PoisonedStab BlightStrike DebilitateCard HobblingShot BlossomShot HeavyShot RainShot Omnislice PhotonCut SolarStrike DeathsDoor'.split()
HEAL_CARDS={'Feed','NotYet'}
POW8={'Stretch':370,'LightningRod':352,'FeedingFrenzy':343,'Aim':344,'DrawCardsNextTurn':305,'SerratedArrows':306,'Gigantification':283,'SelfFormingClay':223,'Automation':212,'Panache':214,'Rebound':216,'EnergyNextTurn':218,'FlexPotion':187,'ReptileTrinket':189,'Regen':190,'Buffer':195}
from memory8 import derive,NEED,Visible
BARE_TAG=math5.tag
GLYPHS={'Sharp':1,'Nimble':2,'Sown':3,'Swift':4,'RoyallyApproved':5}
def marker(c):
    x=c['enchantments']
    if not x or wide1.sown(c)or (c['kind'],x)in [('StrikeIronclad',[['Spiral',1]]),('DefendIronclad',[['Nimble',2]])]:return 0
    if len(x)!=1 or x[0][0]not in GLYPHS or not 1<=x[0][1]<=15:return -1
    return 16*GLYPHS[x[0][0]]+x[0][1]
def etag(c):return BARE_TAG(dict(c,enchantments=[])) if marker(c)>0 else BARE_TAG(c)
KEYS=384
STRANGLER='SlitheringStrangler'
MIX={('TwigSlimeM',STRANGLER):142,('LeafSlimeM',STRANGLER):143,
    **{(a,b,STRANGLER):141 for a in ('TwigSlimeS','LeafSlimeS')for b in ('TwigSlimeS','LeafSlimeS')if 'LeafSlimeS'in (a,b)}}
CODES={130:'Injury',131:'StrikeIronclad/2',132:'Anger/1',**dict(enumerate(CARD8,133))}
PAST=set('Planisphere LuckyFysh EternalFeather SwordOfStone WhiteStar PetrifiedToad StoneCracker Bellows MoltenEgg Shovel TheCourier FrozenEgg Mango OldCoin LeesWaffle Orrery DragonFruit DollysMirror MembershipCard VenerableTeaSet FestivePopper DingyRug'.split())
HOOKS={'UnsettlingLamp':(304,1),'Candelabra':(169,1),'Chandelier':(170,2),'CaptainsWheel':(171,2),'ArtOfWar':(172,1),
       'IntimidatingHelmet':(175,1),'Pocketwatch':(176,1),'IceCream':(177,1),'Shuriken':(178,1),
       'Kunai':(179,1),'MercuryHourglass':(180,1),'Kusarigama':(181,1),'ParryingShield':(182,1),
       'StoneCalendar':(183,7),'Bread':(185,1),'ReptileTrinket':(188,1)}
HOOKS.update({'TungstenRod':(220,1),'BeatingRemnant':(221,1),'SelfFormingClay':(222,1),
              'SturdyClamp':(224,1),'CloakClasp':(225,1),'GamePiece':(226,1),'RainbowRing':(227,8),
              'UnceasingTop':(228,1),'DemonTongue':(229,1),'RuinedHelmet':(230,1),'CharonsAshes':(231,1)})
# Reward, rest-site and enchant-on-acquisition. LavaLamp tracks a post-fight benefit.
PAST.update('MeatOnTheBone WingCharm MiniatureTent LavaLamp RoyalStamp GnarledHammer'.split())
HOOKS.update({'TheAbacus':(349,1),'ScreamingFlagon':(350,1),'ChemicalX':(346,2),'MysticLighter':(347,9),'BurningSticks':(348,1)})
base_view6=wire6.view
def growth_view(g,s):
    child=base_view6(g,s)
    if child is g or not getattr(g,'multi_growth',False):return child
    # A child is cached by ticket. Only its static print table is reusable.
    b=copy.copy(child);b.growth=g.growth;b.count=child.count.copy();b.count[17]=0
    return b
def bind8():
    bind7()
    wire6.view=growth_view
    math5.FOES[('TwoTailedRat',)*3]=swarm8.SWARM
    math5.FOES.update(MIX)
    extend_ss.EASY.update({swarm8.SWARM,*MIX.values()})
    math5.tag=etag
    extend_ss.EASY.update(range(107,120));extend_ss.EASY.update([129])
    fixed_s5.TARGETED.update([37,39,48])
    for k,i in ITEMS8.items():math5.POT_CODE[k]=i;math5.SINGLE[i]=k
    for i,name in CODES.items():
        assert len(math5.KINDS)==i
        math5.KINDS.append(name)
wire7.bind7=bind8
wire7.canon=lambda v:canon(v)if 127<=v[0]<=129 else v
def extend_opening(f):
    b=f['board']
    if 'VexingPuzzlebox'not in dict(b['relics']) or f.get('open_generation'):return f
    m=[v for v in b['hand']if v['cost_modifiers']==[[0,13]]]
    if len(m)!=1:return f
    return dict(f,deck=f['deck']+m,open_generation=True)
def profile(f):
    b=f['board'];rel=dict(b['relics'])
    live=math5.keys(b)
    # Printed deck is a run snapshot. Use actual combat instances with their visible modifications.
    if rel.keys()&{'StoneCracker','Bellows'}:
        assert Counter(c['kind']for c in f['deck'])==Counter(c['kind']for c in live)
        f=dict(f,deck=live)
    return f
def typed_deck(f):
    # The parent table generator assumes unique discountable attacks.
    # Construct each non-basic attack once, then restore the actual zone counts.
    if not any(c['kind']=='ExpectAFight'for c in f['deck']):return f
    def reduce(cards):
        seen=set();z=[]
        for c in cards:
            if c['card_type']=='Attack'and c['kind']!='StrikeIronclad' and math5.val(wide1.base(c))[0]!=0:
                v=math5.val(wide1.base(c))
                if v in seen:continue
                seen.add(v)
            z.append(c)
        return z
    deck=reduce(f['deck'])
    if len(deck)==len(f['deck']):return f
    b=f['board'];cards=reduce(math5.keys(b));assert not b['discard']
    return dict(f,deck=deck,board=dict(b,bag=[[c,1]for c in cards],hand=[]))
@lru_cache(None)
def printed8():return read(Z/'printed.gz')['levels']['1']
class Game8(Game7):
    def slot(self,c):
        if getattr(self,'overflow',False)and [0,13]in c['cost_modifiers']:return super().slot(c)
        if getattr(self,'growth',None) and c['kind']=='Rampage':
            v=(c['level'],dict(c['variables']).get('RampageDamage',0))
            assert v in self.growth,v
            return self.growth[v]
        if getattr(self,'variants',None):
            a=self.variants.get((math5.tag(wide1.base(c)),marker(c)))
            if a is not None:return a
        if getattr(self,'touch',False)and [0,1] in c['cost_modifiers']:
            return self.free_at
        if c['kind']=='StrikeIronclad'and c['enchantments']==[['Spiral',1]]:return self.tags.index((55,c['level']))
        if getattr(self,'sale',None) and c['card_type']=='Attack':
            tag=math5.tag(wide1.base(c));cut=-sum(q for q,t in c['cost_modifiers']if t==8)
            if cut>0 and tag in self.sale:return self.sale[tag][min(cut,c['base_cost'])-1]
        if getattr(self,'tangled',False):
            n=-sum(q for q,t in c['cost_modifiers']if t==8)
            if c['kind']=='StrikeIronclad'and n>=2 and (131,c['level'])in self.tags:return self.tags.index((131,c['level']))
            if c['kind']=='Anger'and n>0:return self.tags.index((132,c['level']))
        return super().slot(c)
    def __init__(self,f):
        f=profile(extend_opening(f));b=f['board'];rel=dict(b['relics'])
        self.rel=rel;self.original_pots=tuple(b['potions'])
        pots=b['potions'];split8=len(pots)>1 and (set(pots)&(ITEMS8.keys()|HEALTH)) and not {ATT,PP}.intersection(pots)
        compat=pots[:1]if split8 else pots
        if 'FairyInABottle'in compat:compat=['BloodPotion'if n=='FairyInABottle'else n for n in compat]
        temp=dict(f,board=dict(b,energy=3,potions=compat,relics=[q for q in b['relics']if q[0]!='RedSkull']))
        if 'RingingTriangle'in rel:
            temp=dict(temp,board=dict(temp['board'],powers=[q for q in b['powers']if q[0]!='RetainHand']))
        # The inherited intent decoder expects the unmodified phase. A
        # weakened 12 is displayed as 9, which is itself a valid printed hit.
        if math5.FOES.get(math5.ids(b))in (114,117,129)and dict(b['enemies'][1]['powers']).get('Weak'):
            es=b['enemies'][:]
            d,n=es[1]['attack'];assert n==1 and d in (6,9)
            es[1]=dict(es[1],attack=[{6:9,9:12}[d],1])
            temp=dict(temp,board=dict(temp['board'],enemies=es))
        if math5.FOES.get(math5.ids(b))==107 and 'RedMask'in rel:
            es=[]
            for e in b['enemies']:
                if e['attack'] and dict(e['powers']).get('Weak'):
                    hit,count=e['attack']
                    assert (hit,count)in ((6,1),(2,2))
                    e=dict(e,attack=[9 if count==1 else 3,count])
                es.append(e)
            temp=dict(temp,board=dict(temp['board'],enemies=es))
        auto_sown=any(map(wide1.sown,f['deck']))and any(c['kind']=='StampedeCard'for c in f['deck'])
        if auto_sown:
            assert sum(c['kind']=='Bash'for c in f['deck'])==sum(map(wide1.sown,math5.keys(b)))==1
            temp=dict(temp,deck=list(map(wide1.base,temp['deck'])),board=dict(temp['board'],
                hand=list(map(wide1.base,b['hand'])),bag=[[wide1.base(c),n]for c,n in b['bag']]))
        if math5.FOES.get(math5.ids(b))==113:
            assert 0<=b['gold']<=65535
            temp=dict(temp,board=dict(temp['board'],gold=b['gold']%256))
        compressed=typed_deck(temp)
        # Let the upstream Armaments constructor consume our larger, checked
        # upgrade print table. Keep the parent module unchanged for all other calls.
        parent=math5.read
        if 'RazorTooth'in rel or any(c['kind']=='Armaments'for c in f['deck']):
            math5.read=lambda p:{'v1':printed8()}if p==math5.J/'generated/levels.gz'else parent(p)
        try:super().__init__(compressed)
        finally:math5.read=parent
        if self.count[98] or 'BlessingOfTheForge'in pots:
            assert not(self.gen or self.pp or self.razor)
            for j,v in enumerate(self.data[:]):
                if v[1]or v[0]in (3,25,33,36,53,66,130):continue
                name=self.names[j]
                card=printed8()[name]
                up=math5.val(card)
                assert up[:2]==(v[0],1) and not marker(card)
                if up in self.data:i=self.data.index(up)
                else:
                    i=len(self.data)
                    if i>=16:raise OverflowError('forged slots')
                    self.data.append(up);self.tags.append(up[:2]);self.names.append(name+'+')
                if int(card['tags'][9:-1])&1:self.x[42+i//8]|=1<<(i%8)
            self.code=[self.enemy,len(self.data),self.strikes,*sum((list(wire7.canon(v))for v in self.data),[])]
        if compressed is not temp:
            self.strikes=sum(int(c['tags'][9:-1])&1 for c in f['deck'])
            self.n=len(f['deck']);self.count=Counter(self.tags[self.slot(c)][0]for c in f['deck'])
            h=self.bin(b['hand']);bag=sum(n*self.bit(c)for c,n in b['bag'])
            assert h+bag==self.bin(f['deck'])
            self.init=(h,bag,0,*self.x);self.start=(0,h+bag,0,*self.x)
        self.sale={}
        if auto_sown:self.x[159]=1
        self.tangled=bool(self.count[51]and self.enemy==112)
        if self.tangled:
            assert not (self.gen or self.razor or self.pp)
            for i,level,cost,damage,guard,tgt in list(self.data):
                if i not in (52,14):continue
                code=131 if i==52 else 132
                self.data.append((code,level,0,damage,guard,tgt));self.tags.append((code,level));self.names.append(CODES[code]+'+'*level)
            assert len(self.data)<=16
            self.code=[self.enemy,len(self.data),self.strikes,*sum((list(wire7.canon(v))for v in self.data),[])]
        if self.count[51]:
            for j,c in enumerate(self.data):
                if c[0]in (52,131):self.x[42+j//8]|=1<<(j%8)
        self.x.extend([0]*(KEYS-len(self.x)))
        self.x[18]=b['energy']
        if 'GremlinHorn'in rel and self.enemy in (111,118):self.x[77]=1
        if self.enemy in MIX.values():
            self.composition=math5.ids(b)
            assert not(self.pp or self.gen or self.razor)
            for j,kind in enumerate(self.composition):
                if kind=='LeafSlimeS':
                    self.x[279]|=1<<j
                    if b['enemies'][j]['attack']:self.x[278]|=1<<j
            if (25,0)not in self.tags:
                assert len(self.tags)<16
                self.tags.append((25,0));self.data.append((25,0,1,0,0,0));self.names.append('Slimed')
                self.code=[self.enemy,len(self.data),self.strikes,*sum((list(wire7.canon(v))for v in self.data),[])]
        if self.enemy==swarm8.SWARM:swarm8.open_board(self.x,b)
        if compressed is not temp:
            for card,count in Counter(math5.val(wide1.base(c))for c in f['deck']if c['card_type']=='Attack'and c['base_cost']>0 and c['kind']!='StrikeIronclad').items():
                if count<=1:continue
                assert not(self.gen or self.pp or self.razor or self.tangled)
                j=self.data.index(card);self.sale[card[:2]]=[]
                for reduction in range(1,card[2]+1):
                    dest=len(self.data)
                    if dest>=16:raise OverflowError('price classes')
                    self.sale[card[:2]].append(dest)
                    self.data.append((220+j,*card[1:]));self.tags.append((220+j,card[1]))
                    self.names.append(self.names[j]+'/-'+str(reduction))
                    self.x[88+dest]=reduction
                    if self.x[42+j//8]>>(j%8)&1:self.x[42+dest//8]|=1<<(dest%8)
            self.code[2]=self.strikes
            if self.sale:self.code=[self.enemy,len(self.data),self.strikes,*sum((list(wire7.canon(v))for v in self.data),[])]
        if self.count[51]and self.count[95]:
            assert not(self.gen or self.pp or self.razor or self.tangled)
            j=next(j for j,c in enumerate(self.data)if c[0]==96)
            i=len(self.data)
            if i>=16:raise OverflowError('rock prices')
            c=self.data[j];assert c[2]==1
            self.sale[c[:2]]=[i]
            self.data.append((220+j,*c[1:]));self.tags.append((220+j,c[1]))
            self.names.append(self.names[j]+'/-1');self.x[88+i]=1
            self.code=[self.enemy,len(self.data),self.strikes,*sum((list(wire7.canon(v))for v in self.data),[])]
        # Separately printed instances can share the same recipe. The
        # state key, physical choices and pile counts still use separate slots.
        self.variants={}
        by=defaultdict(set)
        for c in f['deck']:
            by[math5.tag(wide1.base(c))].add(marker(c))
        for name,marks in by.items():
            if len(marks)==1:continue
            assert not(self.gen or self.pp or self.razor or self.sale or self.tangled) and max(marks)<48
            src=self.tags.index(name)
            for mark in sorted(marks)[1:]:
                j=len(self.tags);assert j<16
                self.variants[name,mark]=j
                self.data.append(self.data[src]);self.tags.append(name);self.names.append(self.names[src]+'#'+str(mark))
                if self.x[42+src//8]>>(src%8)&1:self.x[42+j//8]|=1<<(j%8)
        if self.variants:
            h=self.bin(b['hand']);bag=sum(n*self.bit(c)for c,n in b['bag'])
            assert h+bag==self.bin(f['deck'])
            self.init=(h,bag,0,*self.x);self.start=(0,h+bag,0,*self.x)
            tags=[list(wire7.canon(v))for v in self.data]
            for (name,_),j in self.variants.items():tags[j][0]=236+self.tags.index(name)
            self.code=[self.enemy,len(self.data),self.strikes,*sum(tags,[])]
        if self.count[168]:self.x[307]=1
        if self.count[199]:self.x[355]=1
        tokens=[((151,),[170,0,0,4,0,1]),((164,),[171,0,1,0,0,0]),((163,),[25,0,1,0,0,0]),((165,166,167),[172,0,0,0,0,0])]
        tokens.append(((175,),[176,0,0,0,0,0]))
        for src,item in tokens:
            if any(self.count[k]for k in src)and tuple(item[:2])not in self.tags:
                assert len(self.tags)<16 and not(self.gen or self.pp or self.razor or self.variants)
                self.tags.append(tuple(item[:2]));self.data.append(tuple(item));self.names.append(math5.KINDS[item[0]])
                self.code=[self.enemy,len(self.data),self.strikes,*sum((list(wire7.canon(v))for v in self.data),[])]
        if self.count[175]:self.x[315]=1+self.tags.index((176,0))
        self.maxhp=b['max_hp']
        if 'GamblingChip'in rel:
            self.x[24]=19
            if 'FestivePopper'in rel and list(rel).index('FestivePopper')>list(rel).index('GamblingChip'):self.x[284]=9
        self.touch='TouchOfInsanity'in pots
        if self.touch:
            assert len(self.data)<16 and not(self.gen or self.pp or self.razor)
            self.free_at=len(self.data)
        if self.enemy==113:self.x[318]=b['gold']//256
        self.multi_growth=self.count[17]>1 or self.gen and self.count[17]>0
        if self.multi_growth:
            assert not(self.pp or self.razor or self.sale or self.touch)
            self.x[336]=1
            copies=Counter(c['level']for c in f['deck']if c['kind']=='Rampage')
            if self.gen:
                copies[0]+=1
                if (17,0)not in self.tags:
                    self.data.append(wire6.catalog()['Rampage']);self.tags.append((17,0));self.names.append('Rampage')
                if len(self.data)+sum(n-1 for n in copies.values())>=16:raise OverflowError('pool spare')
            for lv,n in copies.items():
                k=self.tags.index((17,lv))
                for _ in range(n-1):
                    if len(self.data)>=16:raise OverflowError('growth instances')
                    self.data.append((236+k,*self.data[k][1:]));self.tags.append(self.tags[k]);self.names.append(self.names[k])
            self.code=[self.enemy,len(self.data),self.strikes,*sum((list(wire7.canon(v))for v in self.data),[])]
        if self.enemy==119:self.x[82]=sum(1<<j for j,e in enumerate(b['enemies'])if dict(e['powers']).get('Slippery')==1)
        if self.enemy==126:self.x[3]=b['enemies'][0]['block']
        if split8 or 'FairyInABottle'in pots:
            self.x[26]=math5.POT_CODE[pots[0]]
            self.x[158]=0 if len(pots)==1 else math5.POT_CODE[pots[1]]
        if 'LizardTail'in rel:self.x[293]=f['tail_armed']
        if 'RedSkull'in rel or 'DemonTongue'in rel or 'LizardTail'in rel or HEALTH.intersection(pots)or HEAL_CARDS.intersection(c['kind']for c in f['deck']):
            assert 0<b['hp']<=b['max_hp']<=120
            self.x[120:123]=[b['hp'],b['max_hp'],1+int(b['hp']<=b['max_hp']//2)if 'RedSkull'in rel else 0]
        for k,(i,value)in HOOKS.items():
            if k in rel:self.x[i]=value
        if 'Nunchaku'in rel:self.x[174]=1+rel['Nunchaku']%10
        if 'RingingTriangle'in rel:
            assert dict(b['powers']).get('RetainHand')==1
            self.x[21]=1
        if 'GhostSeed'in rel:
            for j,(kind,lv)in enumerate(self.tags):
                if kind in (0,1,35,55):self.x[117+j//8]|=1<<(j%8)
        self.marks={}
        for c in f['deck']:
            mark=marker(c);assert mark>=0
            if mark:
                j=self.slot(c);assert self.x[196+j]in (0,mark)
                self.x[196+j]=mark
                self.marks[j]=mark
        if 'PenNib'in rel:self.x[184]=1+rel['PenNib']%10
        if 'Wuppy'in rel:self.x[168]=f['wuppy']
        if 'JossPaper'in rel:self.x[73]=1+f['prior_exhaust']%5
        if 'Pendulum'in rel:self.x[74]=1+(f['prior_turns']+1)%3
        if 'TuningFork'in rel:
            if self.enemy in (114,117,129):self.x[30]=0
            self.x[173]=1+f['prior_skills']%10
        self.init=(*self.init[:3],*self.x)
        self.start=(*self.start[:3],*self.x)
def shrink_hit(enemy,x,j):
    m=x[12];k=x[13]
    if enemy==4:return [5,16,0][m]
    if enemy==100:return 0 if m==1 else 6+k
    if enemy==101:return (13+k,7+k,0)[m]
    if enemy==102:return (13+k,2+k,0)[m]
    if enemy==103:return (0,8,14)[m]
    if enemy==104:return (9,12,7)[m]+k
    if enemy==115:return 5 if j<2 else (0,8,13)[m]
    if enemy==116:return 4+k if j==0 else (0,8,13)[m]
    if enemy in(117,129):return ((9 if enemy==129 else 12)*(m//3))if not j else (0,9,12)[m%3]
    if enemy==119:return 4 if (j==1)==bool(x[85]) else 3 if m&(1<<j)else 11
    raise AssertionError(enemy)
def costview(b):
    return dict(b,hand=[dict(c,cost_modifiers=[]) if c['kind']=='MomentumStrike'else c for c in b['hand']])
def project8(g,s,b):
    if g.count[210]:assert b['stars']==s[374]+256*s[375]
    if s[27]==22:
        opts=b['choice']
        assert opts['kind']=='PutBack'and not opts['skip']and opts['min']==opts['max']==1 and not opts['picked']
        assert g.bin([o[2] for o in opts['options']])==s[0] and len(b['hand'])>1
        assert b['play'][0]['kind']=='PhotonCut'and g.slot(b['play'][0])+1==s[30]
        v=list(s);v[27]=13;s=tuple(v)
    if s[371]or any(g.count[k]for k in range(204,208)):
        assert (0<s[372]<=3)==bool(s[371])
        es=[]
        for j,e in enumerate(b['enemies']):
            powers=dict(e['powers'])
            if e['hp']:assert powers.pop('Impaled',0)==int(s[371]==j+1)
            es.append(dict(e,powers=list(powers.items())))
        b=dict(b,enemies=es)
    if any(g.count[k] for k in range(200,204)):
        es=[]
        for j,e in enumerate(b['enemies']):
            powers=dict(e['powers'])
            for label,i in [('Poison',356),('Doom',360),('Debilitate',364)]:
                if e['hp']:assert powers.pop(label,0)==s[3+i+j],(label,s[3+i+j],e)
            es.append(dict(e,powers=list(powers.items())))
        b=dict(b,enemies=es)
    if g.enemy==107 and s[47]>1:
        # Check each waiting attacker before adapting to the old all-or-none comparator.
        y=list(s);y[47]=0
        for j,e in enumerate(b['enemies']):
            if e['hp'] and s[47]&(2<<j):
                assert e['attack'] is None
                y[31+j]=(1-s[15]-j)%3
        s=tuple(y)
    if g.enemy==113:
        t=list(s);t[33]+=s[321]*256;t[32]+=s[322]*256;s=tuple(t)
    if getattr(g,'multi_growth',False):
        slots={}
        for i,(name,lv) in enumerate(g.tags):
            if name!=17 or not (s[0]|s[1]|s[2])>>(8*i)&255:continue
            v=(lv,s[323+i]);assert v not in slots
            slots[v]=i
        g.growth=slots
        g=copy.copy(g);g.count=g.count.copy();g.count[17]=0
    if s[342]:
        assert dict(b['powers']).get('Stampede')==1+s[342]
        b=dict(b,powers=[[k,1 if k=='Stampede'else n]for k,n in b['powers']])
    if g.count[174]:
        for c in math5.keys(b)+b['top']:
            if c['kind']=='MomentumStrike'and s[319]:
                assert c['cost']==0 and [0,1]in c['cost_modifiers'],(c['cost'],c['cost_modifiers'])
        b=costview(b)
    if g.count[177]:
        es=[]
        for j,e in enumerate(b['enemies']):
            powers=dict(e['powers'])
            if e['hp']:assert powers.pop('Strangle',0)==s[314+j]
            es.append(dict(e,powers=list(powers.items())))
        b=dict(b,enemies=es)
    if s[290]:
        # A suspended auto-play keeps its parent and all unreleased cards
        # on Play. The visible stack is sufficient to resume the queue.
        lead=s[290]-1;held=s[30]-1
        assert s[27]==9 and g.data[held][0]==19
        remain=[j-1 for j in s[291:294]if j]
        assert [g.slot(c)for c in b['play']]==([lead]if lead<16 else [])+list(reversed(remain))+[held],(lead,remain,held,[g.slot(c)for c in b['play']])
        b=dict(b,play=b['play'][-1:])
    if s[27]==21:
        opts=b['choice']
        assert opts['kind']=='AddFromDrawByType'and not opts['skip']and opts['min']==opts['max']==1 and not opts['picked']
        assert sorted(g.slot(t[2])+1 for t in opts['options'])==[k for k in s[311:314] if k]
        assert b['play'][0]['kind']=='SeekerStrike'and g.slot(b['play'][0])+1==s[30]
        v=list(s);v[27]=9;s=tuple(v)
    if s[27] in (19,20):
        pick=b['choice']
        assert pick and not b['play']
        taken=[pick['options'][j][2]for j in pick['picked']]
        assert (pick['kind'],pick['skip'])==(('DiscardFromHandAndDraw',True)if s[27]==19 else ('MakeFreeInHand',False))
        assert len(taken)==s[285] and len(pick['picked'])==len(set(pick['picked']))
        if s[27]==19:
            assert pick['max']==len(b['hand'])and pick['min']==0
            assert g.bin(taken)+s[0]==g.bin(b['hand'])
            assert s[2]==g.bin(b['discard'])+g.bin(taken)
        else:assert pick['min']==pick['max']==1
        v=list(s);v[27]=0;v[0]=g.bin(b['hand']);v[2]=g.bin(b['discard']);s=tuple(v)
        b=dict(b,choice=None)
    if s[283]:
        assert s[284]==g.free_at+1 and g.touch
        altered=[c for c in math5.keys(b)+b['top']+b['play']+b['exhaust']if [0,1]in c['cost_modifiers']]
        for c in altered:assert math5.tag(c)==g.tags[s[283]-1]and c['cost']==0
        assert len(altered)<=1
        if any(c in b['hand']for c in altered):
            if any(c['kind']=='Stomp'for c in altered):b=free_stomp(b)
            g=copy.copy(g);g.tags=g.tags+[g.tags[s[283]-1]]
            v=list(s);assert v[41]==0;v[41]=s[284];s=tuple(v)
    if 'Nunchaku'in getattr(g,'rel',{}):
        assert 1+dict(b['relics'])['Nunchaku']%10==s[177]
    if 'PenNib'in getattr(g,'rel',{}):assert 1+dict(b['relics'])['PenNib']%10==s[187]
    if g.count[27] and g.count[51] and not g.tangled:
        hand=[]
        for card in b['hand']:
            if card['kind']=='Stomp':
                rawcost=max(0,card['base_cost']-s[40]+1)
                assert card['cost']==(0 if s[74]else max(0,rawcost-s[91+g.slot(card)])),(card['cost'],rawcost,s[91+g.slot(card)])
                card=dict(card,cost=0 if s[74]else rawcost)
            hand.append(card)
        b=dict(b,hand=hand)
    if g.tangled:
        # Validate the full surcharge margin here; project the legacy saturated
        # counter only in the comparison view.
        copy_x=list(s)
        for c in math5.keys(b)+b['top']:
            j=g.slot(c);tag=g.data[j][0]
            if c['card_type']=='Attack'and c['base_cost']>=0:
                n=-sum(q for q,t in c['cost_modifiers']if t==8)
                if tag not in (52,131,132):
                    assert min(g.data[j][2]+1,n)==s[91+j],(tag,n,s[91+j])
                    copy_x[91+j]=min(g.data[j][2],n)
                if c in b['hand']and c['kind']!='Stomp'and not s[74] and not s[41]:
                    assert c['cost']==max(0,c['base_cost']+s[52]-n),(c['kind'],c['cost'],n,s[52])
        s=tuple(copy_x)
    if g.count[75]and not g.gen:
        for c in math5.keys(b)+b['top']+b['play']:
            if c['kind']=='Thrash':
                expected=g.data[g.slot(c)][3]+(s[136]+256*s[137])//100
                assert c['damage']==expected,(c['damage'],expected)
    if g.marks:
        for c in math5.keys(b)+b['exhaust']+b['top']+b['play']:
            j=g.slot(c)
            if s[283]and j==g.free_at:j=s[283]-1
            assert marker(c)==g.marks.get(j,0),(j,c['kind'],marker(c),g.marks.get(j,0))
    if len(s)>198:
        if {'ShacklingPotion','BeetleJuice'}&set(g.original_pots):
            x=s[3:];enemies=[]
            for j,e in enumerate(b['enemies']):
                if not e['hp']:enemies.append(e);continue
                powers=dict(e['powers'])
                n=powers.pop('ShacklingPotion',0)
                assert n==7*((x[301]>>j)&1)
                if n:powers['ManglePower']=powers.get('ManglePower',0)+n
                shrink=powers.pop('Shrink',0)
                assert x[297+j]==shrink
                if shrink and e['attack']:
                    base=shrink_hit(g.enemy,x,j)
                    assert base
                    point=max(0,base+x[111+j]-x[128+j])
                    numerator=point*(3 if powers.get('Weak')else 4)*(3 if x[16]else 2)
                    denom=16 if x[150]and powers.get('Vulnerable')else 8
                    assert e['attack'][0]==7*numerator//(10*denom),(e,base,numerator,denom)
                    e=dict(e,attack=[numerator//denom,e['attack'][1]])
                enemies.append(dict(e,powers=list(powers.items())))
            b=dict(b,enemies=enemies)
        if g.count[146]:
            counters=sorted(n for k,n in b['powers']if k=='TheBomb')
            assert counters==[1]*s[306]+[2]*s[305]+[3]*s[298],(counters,s[306],s[305],s[298])
            b=dict(b,powers=[t for t in b['powers']if t[0]!='TheBomb'])
        own=dict(b['powers'])
        for name,i in POW8.items():assert own.get(name,0)==s[3+i],(name,own.get(name),s[3+i])
        if POW8.keys()&own.keys():b=dict(b,powers=[t for t in b['powers']if t[0]not in POW8])
        if 'PowderedDemise'in getattr(g,'original_pots',()):
            enemies=[]
            for j,e in enumerate(b['enemies']):
                lane=int(math5.ids(b)[j]in ('GasBomb','EyeWithTeeth'))if g.enemy in (111,118)else j
                if e['hp']:assert s[194+lane]==dict(e['powers']).get('Demise',0)
                enemies.append(dict(e,powers=[t for t in e['powers']if t[0]!='Demise']))
            b=dict(b,enemies=enemies)
    if g.enemy in MIX.values():
        assert g.composition==math5.ids(b)
        x=s[3:]
        for j,v in enumerate(b['enemies']):
            assert v['hp']==x[j]
            if not x[j]:continue
            assert v['block']==x[3+j]
            fields=dict(Vulnerable=x[6+j],Weak=x[9+j],Strength=x[111+j]-x[128+j],ManglePower=x[128+j])
            assert dict(v['powers'])=={name:q for name,q in fields.items()if q}
            kind=g.composition[j]
            if kind==STRANGLER:d=(0,8,13)[x[12]%3]
            elif kind=='TwigSlimeS':d=5
            elif kind=='LeafSlimeS':d=4*int(bool(x[278]&(1<<j)))
            else:d=int(x[12]>2)*(12 if kind=='TwigSlimeM'else 9)
            if d:
                d=max(0,d+fields['Strength'])*(3 if fields['Weak']else 4)//4
                if x[150]and fields['Vulnerable']:d//=2
                assert v['attack']==[d,1],(kind,d,v['attack'])
            else:assert not v['attack']and v['intent']==('Debuff'if kind==STRANGLER else 'StatusCard'),(kind,v['intent'])
        g=copy.copy(g);g.hp=[]
        b=dict(b,enemies=[])
    if g.enemy==swarm8.SWARM:
        assert math5.ids(b)==('TwoTailedRat',)*len(b['enemies'])
        swarm8.check_pack(s,b)
        g=copy.copy(g);g.hp=[]
        b=dict(b,enemies=[])
    return project7(g,s[:179],b)
def free_stomp(b):
    # The legacy comparator recognizes Stomp's displayed free price only under mode 13.
    return dict(b,hand=[dict(c,cost_modifiers=c['cost_modifiers']+[[0,13]])if c['kind']=='Stomp'and [0,1]in c['cost_modifiers']else c for c in b['hand']])
def compare8(g,s,m,f):
    b=f['board'];project8(g,s,b)
    if g.count[174]:b=costview(b);f=dict(f,board=b)
    if s[283]and g.count[27]:b=free_stomp(b);f=dict(f,board=b)
    if g.enemy in (111,118) and not s[27]:
        # Insertions and dead entries can put the live minion at a position
        # beyond the compact action range. Map before the old potion codec.
        kinds=math5.ids(b);minion='GasBomb' if g.enemy==111 else 'EyeWithTeeth'
        def target(text):
            if not text.startswith('DrinkPotion')or 'target: None'in text:return text
            j=int(re.findall(r'[0-9]+',text)[-1])
            assert b['enemies'][j]['hp']>0
            return text.replace('Some('+str(j)+')','Some('+str(int(kinds[j]==minion))+')')
        f=dict(f,detail=list(map(target,f['detail'])))
    if 'Wuppy'in getattr(g,'rel',{})and 'pet'in f:assert f['pet']==s[171]
    if g.enemy==swarm8.SWARM:
        v=swarm8.translate(g,s,f,wire6.menu)
    elif s[27]==18 and getattr(g,'pp',False):
        assert f['detail']==['CombatResolveChoice { option: Some('+str(j)+') }'for j in range(3)]+['CombatResolveChoice { option: None }']
        v={98+i:i for i in range(4)}
    else:
        v=wire6.menu(view7(g,s),dict(f,board=wire6.zero_view(b,s))if getattr(g,'gen',False)else f)
    if s[283] and not s[27]:
        for j,k in enumerate((88,89,90,93,120)):
            if k in v:v[102+g.free_at if j==4 else 1+4*g.free_at+j]=v.pop(k)
    mat=m.menu(g,s);assert sorted(v)==mat,(v,mat,f['detail'])
    return v
def suspended(g,s,a,m,hp,nf):
    from fractions import Fraction
    c,_,_,d,rows=m.step(g,s,a)
    assert not c
    if rows[0][1][79]!=2:return
    paid=sum(max(0,p-t)for p,t in nf['paid'])
    lives=set()
    total=Fraction();found=Counter()
    for n,y in rows:
        cost,den,opts=0,1,[(1,y)]
        if not y[27]and (any(y[3:6])or y[60]or y[236]or y[89]):
            assert m.menu(g,y)==[0]
            cost,_,_,den,opts=m.step(g,y,0)
        if g.enemy==swarm8.SWARM and opts[0][1][243]:
            if 'board'not in nf and paid<hp:
                # Automatic play limits exclude late swarm damage.
                assert not opts[0][1][242]
                total+=Fraction(n,d);continue
            if 'board'in nf:
                b=nf['board'];h=g.bin(b['hand']);r=g.bin(b['discard']);bag=g.bin(b['top'])+sum(k*g.bit(t)for t,k in b['bag'])
                part=[v for v in opts if v[1][:3]==(h,bag,r)]
                if not part:total+=Fraction(n,d);continue
                (wt,mid),=part
                total+=Fraction(n*(den-wt),d*den)
                _,_,_,e,group=m.step(g,mid,0)
                opts=[(wt*u,z)for u,z in group];den*=e
        for q,z in opts:
            mass=Fraction(n*q,d*den);total+=mass
            bill=cost+z[138]
            if paid!=(bill-128*int(not z[123])if g.x[121]else min(hp,bill)):continue
            if z[138]:
                # Shield's random owner damage is a mandatory settlement.
                assert m.menu(g,z)==[0]
                fee,_,_,one,[(weight,y2)]=m.step(g,z,0)
                assert fee==z[138] and one==weight==1
                z=y2
            if 'board'not in nf:
                if (not z[123]if g.x[121]else hp<=paid) or not (any(z[3:6])or z[60]or z[236]):
                    life=z[123]if g.x[121]else max(0,hp-paid)
                    limit=z[124]if g.x[121]else g.maxhp
                    settled=min(limit,life+6+12*int('MeatOnTheBone'in g.rel and 2*life<=limit)) if life else 0
                    if nf['settled']==settled:found[None]+=mass;lives.add(settled)
            else:
                if nf['board']['hp']!=(z[123]if g.x[121]else hp-paid):continue
                try:project8(g,z,nf['board'])
                except AssertionError:continue
                found[z]+=mass
    assert total==1 and len(found)==1,(total,paid,hp,len(found),nf.get('settled'))
    if 'board'not in nf:
        assert lives=={nf['settled']}
    (y,q),=found.items()
    return y,paid,q.numerator,q.denominator
def billed(g,s,a,m,hp,nf):
    cost,draw,turn,d,rows=m.step(g,s,a)
    assert sum(w for w,_ in rows)==d
    paid=sum(max(0,p-t)for p,t in nf['paid'])
    b=nf.get('board');found=Counter()
    for w,v in rows:
        amount=cost+v[138];death=(not v[123])if g.x[121]else hp<=amount
        if paid!=(amount-128*int(death)if g.x[121]else min(hp,amount)):continue
        if v[138]:
            z=list(v);z[138]=0;y=tuple(z)
        else:y=v
        if b:
            if death or (v[123]if g.x[121]else hp-paid)!=b['hp']:continue
            if g.bin(b['hand'])!=y[0]:continue
            try:project8(g,y,b)
            except AssertionError:continue
            if v[138]and not found[y]:
                assert m.menu(g,v)==[0]
                c,_,_,n,opts=m.step(g,v,0)
                assert c==v[138] and n==1 and opts==[(1,y)]
            found[y]+=w
        elif death or not(any(y[3:6])or y[60]or y[236]):
            life=v[123]if g.x[121]else hp-paid
            assert nf['settled']==(0 if death else min(g.maxhp,life+6))
            found[None]+=w
    assert len(found)==1,(paid,len(found),d,nf.get('settled'))
    (y,w),=found.items()
    return y,paid,w,d
def edge8(g,s,a,m,hp,nf):
    if wire6.isdrink(s,a):
        b=nf['board'];offered=wire6.offered(b)
        assert hp==b['hp']and not any(x!=y for x,y in nf['paid'])
        ticket,den,*row=map(int,m.call(g,'offer',s,a,*offered))
        pool=list(range(1,34));q=0
        for i in offered:q=q*len(pool)+pool.index(i);pool.remove(i)
        assert den==32736 and q==ticket
        project8(g,row,b)
        return tuple(row),0,1,den
    if ((a==0 and s[79]==1 and any(c[3]and s[0]>>(j*8)&255 for j,c in enumerate(g.data))) or (s[79]==2 and s[27])):
        got=suspended(g,s,a,m,hp,nf)
        if got is not None:return got
    if 'board'not in nf and (g.count[137] or 'FruitJuice'in g.original_pots):
        # Max HP can change on a fatal hit before the end-of-combat heal.
        _,_,_,_,out=m.step(g,s,a)
        limit,={t[124]for _,t in out}
        g=copy.copy(g);g.maxhp=limit
    if 'board'not in nf and 'MeatOnTheBone'in g.rel:
        paid=sum(max(0,p-t)for p,t in nf['paid'])
        if g.x[121]:
            _,_,_,_,out=m.step(g,s,a)
            life,={t[123]for _,t in out}
        else:life=max(0,hp-paid)
        assert nf['settled']==(min(g.maxhp,life+6+12*(2*life<=g.maxhp))if life else 0)
        # Project the verified post-combat-only increment out of the S5 observer.
        nf=dict(nf,settled=min(g.maxhp,life+6)if life else 0)
    queue=(s[290]>0 or (1<=a<=4*len(g.data) and g.data[(a-1)//4][0] in (40,99)) or a in (82,87)and 43 in (s[29],s[161]))
    if queue or a==0 and s[356]==2 or (a==0 and s[185] and sum(h>0 for h in [*s[3:6],s[60]])>1):
        return billed(g,s,a,m,hp,nf)
    if g.enemy==swarm8.SWARM:z,c,w,d=swarm8.joint(g,s,a,m,hp,nf,project8)
    else:z,c,w,d=edge7(g,s,a,m,hp,nf)
    if z is not None and 'Wuppy'in getattr(g,'rel',{}) and 'pet'in nf:assert z[171]==nf['pet']
    return z,c,w,d
wire7.project7=project8
check.project=project8;check.compare=compare8;check.audit_edge=edge8
class Unit8(Unit7):
    def __init__(self,tag,offset=0):
        self.ir=setup('prod');self.shift=offset;bind8()
        path=Z/'build'/tag
        assert hashfile(path/'service.exe')==read(path/'meta.json')['binary']
        self.p=subprocess.Popen([path/'service.exe'],stdin=-1,stdout=-1)
        self.width=KEYS+3;self.legacy=False;self.events=[]
    def call(self,g,cmd,s,*args):
        q=super().call(g,cmd,s,*args)
        if q and q[0]=='stop':raise ValueError((cmd,q))
        return q
@contextmanager
def worker8(tag,offset=0):
    unit=Unit8(tag,offset)
    try:yield unit
    finally:
        if unit.p.poll()is None:unit.close()
