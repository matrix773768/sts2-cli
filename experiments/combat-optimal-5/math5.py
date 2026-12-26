"""Extensions: public observations, exact integer units, offline proof calls."""
from opt import *
from fractions import Fraction
import math
KINDS=NAMES2+['Bludgeon','IronWave','PommelStrike','ShrugItOff','Inflame','Impervious',
 'Bloodletting','Dismantle','TwinStrike','PerfectedStrike','Anger','EvilEye','Salvo','Rampage',
 'BattleTrance','Headbutt','NeowsFury',None,None,'Thunderclap','Uppercut','Slimed','SetupStrikeCard','Stomp','RageCard','MoltenFist','Breakthrough','Hemokinesis','Taunt','Dazed','Cleanse','NimbleDefend','Clumsy','InfernoCard','Bully','Peck','Havoc','Tremble','Cinder','SwordBoomerang','DaggerThrow','NullCard','Equilibrium','Unrelenting','AshenStrike','StampedeCard','Spite','ExpectAFight','Strike-reduced','PoorSleep','CrimsonMantle','Strike-Spiral','FightMe','Clash','DingyDagger','EpicRetrieval','SculptingStrike','Ethereal-Strike','Ethereal-Defend','Ethereal-Anger','Whirlwind','ViciousCard','Infection','BodySlam','Conflagration','FiendFire','HowlFromBeyond','Mangle','PactsEnd','Pillage','TearAsunder','Thrash','InfernalBlade','BurningPact','FeelNoPainCard','BloodWall','Brand','ForgottenRitual','Offering','Dominate','TrueGrit','SecondWind','FlameBarrierCard','StoneArmor','DemonFormCard','Pyre','CrueltyCard','RuptureCard','Fasten','ColossusCard','OneTwoPunchCard','PrimalForce','GiantRock','DrumOfBattleCard','Armaments','Cascade','BarricadeCard','Unmovable','JuggernautCard','DramaticEntrance','Finesse','FlashOfSteel','Impatience','MasterOfStrategy','MindBlast','Production','Prolong','Prowess','Scrawl','Shockwave','UltimateDefend','UltimateStrike','EternalArmor','Fisticuffs']
POTS=['','ExplosiveAmpoule','FirePotion','BlockPotion','LiquidBronze','MazalethsGift','DexterityPotion','SpeedPotion','SwiftPotion','LiquidMemories','Ashwater','StrengthPotion']
POT_CODE={s:i for i,s in enumerate(POTS)}
POT_CODE.update(SoldiersStew=14,CureAll=15,Clarity=16,ShipInABottle=17,DropletOfPrecognition=18,RadiantTincture=19,Duplicator=21,FairyInABottle=23,EnergyPotion=24)
SINGLE={i:s for s,i in POT_CODE.items()}
FOES={('CubexConstruct',):0,('Mawler',):4,('PunchConstruct',):18,('Nibbit','Nibbit'):7,('CalcifiedCultist','Seapunk'):19,
 ('FuzzyWurmCrawler',):100,('Nibbit',):101,('Seapunk',):102,('ShrinkerBeetle',):103,('SludgeSpinner',):104,('Toadpole','Toadpole'):105}
FOES[('CorpseSlug','CorpseSlug')]=107
FOES[('CorpseSlug',)*3]=107
FOES[('HauntedShip',)]=108
FOES[('ShrinkerBeetle','FuzzyWurmCrawler')]=110
FOES[('LivingFog',)]=111
FOES[('VineShambler',)]=112
FOES[('GremlinMerc',)]=113
FOES[('Fogmog',)]=118
FOES[('CalcifiedCultist','DampCultist')]=124
FOES[('PhrogParasite',)]=128
FOES[('FossilStalker',)]=125
FOES[('SewerClam',)]=126
FOES[('PhantasmalGardener',)*4]=127
FOES[('Inklet','Inklet','Inklet')]=119
FOES[('TwigSlimeM','Flyconid')]=117
FOES[('LeafSlimeM','Flyconid')]=129
FOES[('SnappingJaxfruit','SlitheringStrangler')]=116
FOES[('SnappingJaxfruit','Flyconid')]=114
FOES[('TwigSlimeS','TwigSlimeS','SlitheringStrangler')]=115
ELITE=['BygoneEffigy','Byrdonis','SkulkingColony','TerrorEel']
for i,foe in enumerate(ELITE):FOES[(foe,)]=120+i
RAID=['','CrossbowRubyRaider','AssassinRubyRaider','AxeRubyRaider']
for ordered in itertools.permutations(RAID[1:]):FOES[ordered]=109
RAID.append('BruteRubyRaider')
for ordered in itertools.permutations(RAID[2:]):FOES[ordered]=109
RAID.append('TrackerRubyRaider')
for ordered in itertools.permutations(RAID[1:],3):FOES[ordered]=109
SLIMES=['','TwigSlimeS','LeafSlimeS','LeafSlimeM','TwigSlimeM']
for ordered in itertools.permutations(SLIMES[1:]):FOES[ordered]=106
for mid in SLIMES[3:]:
    for ordered in itertools.permutations([SLIMES[1],SLIMES[2],mid]):FOES[ordered]=106
def unit(n,k):
    return math.lcm(*(math.comb(j,r)for j in range(1,n+1)for r in range(min(k,j)+1)))
def tag(c):
    if c['keywords']=='Some(KeywordOverride(2))'and c['kind']in ['StrikeIronclad','DefendIronclad','Anger']:
        return 61+['StrikeIronclad','DefendIronclad','Anger'].index(c['kind']),c['level']
    if c['kind']=='StrikeIronclad'and any(mode==8 for d,mode in c['cost_modifiers']):return 52,c['level']
    if c.get('enchantments'):
        if c['kind']=='StrikeIronclad'and c['enchantments']==[['Spiral',1]]:return 55,c['level']
        assert c['kind']=='DefendIronclad' and c['enchantments']==[['Nimble',2]]
        return 35,c['level']
    return KINDS.index(c['kind']),c['level']
def line(v):return ' '.join(map(str,v))
def ids(b):return tuple(x['kind'].split('"')[1]for x in b['enemies'])
def keys(b):return [*b['hand'],*(v for v,k in b['bag'] for _ in range(k)),*b['discard']]
def val(c):
    return (*tag(c),max(0,c['base_cost']),1 if c['kind']in ('BodySlam','MindBlast')else c['damage'],c['block']+2*(tag(c)[0]==35),{'None':0,'Self_':0,'Enemy':1,'AllEnemies':2,'Random':3}[c['target']])
class Game:
    def __init__(self,f):
        b=f['board']
        self.enemy=FOES[ids(b)]
        assert b['turn']==1 and (b['energy']==3 or f.get('open_generation')and b['energy']==5)
        self.data=sorted(set(map(val,f['deck'])))
        if any(row[0]==60 for row in self.data):
            counts=Counter(val(c)for c in f['deck'])
            assert all(n==1 or c[0]in (0,1,14)for c,n in counts.items())
            self.data+=[({0:61,1:62,14:63}[kind],*rest)for kind,*rest in self.data if kind in (0,1,14)]
        if any(row[0]==51 for row in self.data):
            counts=Counter(val(c) for c in f['deck'])
            assert all(n==1 or v[3]==0 or v[0]==0 for v,n in counts.items())
            self.data.extend((52,v[1],0,v[3],0,1)for v in counts if v[0]==0 and (v[1]==0 or counts[v]>1))
        if any(row[0]==98 for row in self.data):
            levels=read(J/'generated/levels.gz')['v1']
            for item in list(self.data):
                if item[1]or item[0]in (3,25,33,36,98):continue
                nc=val(levels[KINDS[item[0]]])
                assert nc[:2]==(item[0],1)
                if nc not in self.data:self.data.append(nc)
        if any(row[0]==95 for row in self.data):
            [u]=[row[1]for row in self.data if row[0]==95]
            self.data.append((96,u,1,20+4*u,0,1))
        if self.enemy==128:self.data.append((66,0,0,0,0,0))
        if self.enemy in (108,118):self.data.append((33,0,0,0,0,0))
        if self.enemy in (106,117,129):self.data.append((25,0,1,0,0,0))
        self.razor='RazorTooth'in dict(b['relics'])
        if self.razor:
            levels=read(J/'generated/levels.gz')['v1']
            counts=Counter(val(c)for c in f['deck'])
            def raised(c):
                if c[1] or c[0]in (3,25,33,36,76):return c
                nc=val(levels[KINDS[c[0]]])
                assert nc[:2]==(c[0],1)
                return nc
            for c in counts:
                if (counts[c]>1 or c[0]==14)and raised(c)not in self.data:self.data.append(raised(c))
            self.alt=list(map(raised,self.data))
        assert len(self.data)<=16
        self.tags=[c[:2]for c in self.data]
        assert len(set(self.tags))==len(self.tags)
        self.count=Counter(tag(c)[0]for c in f['deck'])
        self.names=[KINDS[k]+('+'if lv else '')for k,lv in self.tags]
        self.strikes=sum(int(c['tags'][9:-1])&1 for c in f['deck'])
        self.code=[self.enemy,len(self.data),self.strikes,*sum(map(list,self.data),[])]
        if self.razor:
            self.code[1]+=16
            for j,c in enumerate(self.alt):
                self.code.extend([*c,self.data.index(c)if c in self.data else j])
        self.n=len(f['deck'])
        self.hp=[m['hp']for m in b['enemies']]
        self.x=[0]*160;self.x[:min(3,len(self.hp))]=self.hp[:3];self.x[57]=self.hp[3]if len(self.hp)==4 else 0;self.x[14]=int(self.enemy in [0,18]);self.x[18]=b['energy']
        self.x[19]=b['block']
        self.triple=bool(f.get('triple'))
        if f.get('open_generation'):
            for v in b['hand']:
                if v['cost_modifiers']==[[0,13]]:
                    idx={'Attack':38,'Skill':141,'Power':142}[v['card_type']]if self.triple else 38
                    if self.triple:
                        assert self.count[tag(v)[0]]==1
                        if v['card_type']=='Attack'and (tag(v)[0]>=103 or tag(v)[0]==16):idx=141
                    assert self.x[idx]==0
                    self.x[idx]=1+self.tags.index(tag(v))
        if sum(self.count[i]for i in (100,101,102)):
            assert sum(self.count[i]for i in (100,101,102))==1
            assert not b['potions'] and not b['powers'] and self.enemy in (0,4,7,100)
            assert self.enemy!=7 or not self.count[102]
            assert set(self.count)<={0,1,2,3,4,5,6,7,9,11,12,13,15,17,18,19,23,24,26,29,32,38,41,48,50,76,100,101,102}
            assert set(dict(b['relics']))<={'BurningBlood','WingedBoots'}
            self.x[155]=int(self.count[101]>0)
        if self.enemy==126:self.x[126]=10;self.x[3]=9
        if self.enemy==122:self.x[64]=21
        if self.enemy==123:self.x[66]=dict(b['enemies'][0]['powers'])['Shriek']
        if b['potions']==['Duplicator','DexterityPotion']:self.x[26]=22
        elif b['potions']==['DropletOfPrecognition','RadiantTincture']:self.x[26]=20
        elif b['potions']==['BlockPotion','ExplosiveAmpoule']:self.x[26]=12
        elif b['potions']==['BlockPotion','SwiftPotion']:self.x[26]=13
        else:
            assert len(b['potions'])<=1
            self.x[26]=POT_CODE[next(iter(b['potions']),'')]
        self.x[37]=int(bool(self.count[27]))
        rel=dict(b['relics'])
        if self.x[26]==23 or 'RedSkull'in rel and b['hp']>b['max_hp']//2:
            assert self.enemy==109 and 0<b['hp']<=b['max_hp']<=96
            self.x[120:123]=[b['hp'],b['max_hp'],int('RedSkull'in rel)]
        if self.enemy==107:
            moves=[[[9,1],None,[3,2]].index(v['attack'])for v in b['enemies']]
            self.x[12]=moves[0]
            for j,m in enumerate(moves):self.x[28+j]=(m-moves[0]-j)%3
        if self.enemy==119:self.x[82]=7;self.x[12]=2
        if 'HornCleat'in rel:self.x[84]=1
        if 'MiniatureCannon'in rel:self.x[116]=1
        if self.count[60]:
            for j,(k,v)in enumerate(self.tags):
                if k==61:self.x[42+j//8]|=1<<(j%8)
        if 'CentennialPuzzle'in rel:self.x[139]=1
        if 'PaperPhrog'in rel:self.x[140]=1
        if 'BeltBuckle'in rel and self.x[26]:self.x[108]=1
        if 'SparklingRouge'in rel:self.x[107]=2
        if 'BagOfMarbles'in rel:
            for j,v in enumerate(b['enemies']):
                p=dict(v['powers'])
                if j==0 and self.enemy in (0,18):self.x[14]=p.get('Artifact',0)
                self.x[6+j if j<3 else 59]=p.get('Vulnerable',0)
        if 'Permafrost'in rel:self.x[81]=1
        if self.count[50]:self.x[80]=1
        if 'GremlinHorn'in rel and len(self.hp)>1:self.x[77]=1
        if 'HappyFlower'in rel:self.x[78]=1+rel['HappyFlower']%3
        if 'JossPaper'in rel:self.x[73]=1+f.get('prior_exhaust',0)%5
        if 'Pendulum'in rel:self.x[74]=1+(f.get('prior_turns',0)+1)%3
        self.x[75]=int(bool(self.count[48]or self.count[72]))
        self.x[132]=int(bool(self.count[74]))
        self.x[72]=int('Vambrace'in rel)
        self.x[69]=int('RippleBasin'in rel)
        self.x[48]=int('Orichalcum'in rel)
        self.x[47]=int('OrnamentalFan'in rel)
        self.x[40]=int('LetterOpener'in rel);self.x[41]=int('StrikeDummy'in rel)
        for c in f['deck']:
            j=self.tags.index(tag(c));self.x[42+j//8]|=(int(c['tags'][9:-1])&1)<<(j%8)
        for power,n in b['powers']:self.x[{'Strength':17,'Vigor':39,'Thorns':31,'Dexterity':32,'Plating':83}[power]]=n
        if self.enemy==106:
            slots=[SLIMES.index(k)for k in ids(b)]
            self.x[28:31]=slots[:3]
            if len(slots)==4:self.x[61]=slots[3]
            self.x[12]=int(bool(b['enemies'][ids(b).index(SLIMES[2])]['attack']))
        if self.enemy in (114,117,129):
            self.x[12]=[None,[9,1],[12,1]].index(b['enemies'][1]['attack'])
            assert self.x[12]
            if 'TuningFork'in rel:self.x[30]=1+f.get('prior_skills',0)%10
        if self.enemy==113:
            assert b['gold']<=255
            self.x[30]=b['gold']
        if self.enemy==109:self.x[28:31]=[RAID.index(k)for k in ids(b)]
        self.init=(self.bin(b['hand']),sum(n*self.bit(c) for c,n in b['bag']),0,*self.x)
        assert self.init[0]+self.init[1]==self.bin(f['deck'])
        self.start=(0,self.bin(f['deck']),0,*self.x)
    def slot(self,c):
        key=tag(c)
        if key in self.tags:return self.tags.index(key)
        if key==(52,1):return self.tags.index((0,1))
        assert self.razor and key[1]==1
        return self.tags.index((key[0],0))
    def bit(self,c):return 1<<(8*self.slot(c))
    def bin(self,zone):return sum(self.bit(c)for c in zone)
    def label(self,a):
        if a in [0,81,82,83,255]:return {0:'end',81:'done',82:'potion',83:'discard',255:'open'}[a]
        if a in (87,91):return 'potion2'if a==87 else 'discard2'
        if a in (92,93):return 'fire:3'if a==92 else 'free:3'
        if 84<=a<=86:return 'fire:'+str(a-84)
        if 88<=a<=91:return 'free:'+str(a-88)
        if a>=65:return 'pick '+self.names[a-65]
        return self.names[(a-1)//4]+(':'+str((a-1)%4)if self.data[(a-1)//4][5]==1 else '')
    def units(self,t,s=None):
        p=self.count
        upper=self.n
        if self.enemy==128:
            upper+=3*t
            if s is not None:
                j=self.tags.index((66,0))
                upper+=sum((v>>(8*j))&255 for v in s[:3])
        if self.enemy==108:upper+=5
        if self.enemy==118:
            upper+=3*t
            if s is not None:
                j=self.tags.index((33,0))
                upper+=sum((v>>(8*j))&255 for v in s[:3])
        actual=lambda j:sum((v>>(8*j))&255 for v in s[:3]) if s is not None else 0
        if s is not None:upper+=sum(actual(j)for j,(k,u)in enumerate(self.tags)if k==25)
        extra=max([0]+[(1+u if k==6 else 1 if k in (7,44) else 3+u)for k,u in self.tags if k in (6,7,18,44)])
        # All denominators are multiples of the corresponding conditional counts.
        rolls=0 if not extra else (1 if p[6]+p[7]+p[18]+p[44]==1 else 3+3*p[10]+int(p[18]>0))
        if self.enemy in (106,117,129):
            extra=max(1,extra);rolls=3+3*p[10]+int(p[18]>0)
            upper+=len(self.hp)*((t+1)//2)
        if p[20] and extra:rolls=max(rolls,3+3*p[10]+int(p[18]>0))
        if self.x[73]:extra=max(1,extra);rolls+=1
        if p[14]:
            # One new Anger per play. At most ten initially held; every
            # additional play needs a new draw or a selected discard.
            assert not p[10]
            growth=max(p[14],sum(actual(j)for j,(k,u)in enumerate(self.tags)if k in (14,63)));recall=sum(2+u for k,u in self.tags if k==20)
            for _ in range(t):growth+=min(growth,10 if (p[16]or p[46])else (7 if self.x[73]else 6 if self.x[74]else 5))+extra*rolls+recall+3*(self.x[26]in (8,13))
            upper+=growth-p[14]
        if self.x[26]in (8,13):extra=max(3,extra);rolls=max(rolls,3 if p[6]+p[7] else 0)+1
        if self.x[26]==16:extra=max(1,extra);rolls+=1
        if self.x[26]==15:extra=max(2,extra);rolls=max(rolls,4 if p[6]+p[7]else 0)+1
        if any(p[k]for k in (104,105,106,107,112)):
            assert sum(p[k]for k in range(103,118))==1
            extra=max(extra,10 if p[112]else 4);rolls+=2
        if p[65]:
            assert p[65]==1 and p[2]==1 and not any(p[j]for j in [23,24,29,32,41])
            extra=max(extra,2);rolls+=1
        if p[99]:
            assert p[99]==1 and p[7]<=1 and len(self.hp)<=2
            extra=max(extra,1);rolls+=2
        if p[97]:
            extra=max(extra,2);rolls+=4
        if p[82]:
            extra=max(extra,5);rolls+=5
        if p[81]or p[89]:rolls+=4 if extra else 0
        if p[77]:
            extra=max(extra,3)
            rolls+=4
        if self.x[139]:
            extra=max(extra,3);rolls+=1
            if p[14]:upper+=3*t
        q=unit(upper,extra)
        if p[40]or p[42]or p[43]:
            # One charged event can include the draw of an autoplayed card
            # and its own replacement draw, or four independent hits.
            rolls=max(rolls,3+3*p[10])
            if p[40]:q*=unit(upper,1)*math.lcm(*range(1,len(self.hp)+1))
            if p[42]:q=math.lcm(q,unit(10,1))
            if p[43]:q=math.lcm(q,(12 if len(self.hp)==4 else 6)**(4 if self.razor else max(3+u for k,u in self.tags if k==43)))
        if p[49]:
            rolls+=1
            q=math.lcm(q,unit(10,1)**2*math.lcm(*range(1,len(self.hp)+1))*(unit(upper,extra)if p[6]else 1))
        if self.x[26]in (21,22)and p[42]:q=math.lcm(q,unit(10,1)**2)
        if self.x[18]>3 and rolls:rolls+=3
        if self.x[38]and rolls:rolls+=1
        if self.x[26]in (19,20):rolls+=2
        if self.x[77]:
            rolls+=2*(len(self.hp)-1)
            q=unit(upper,1)*unit(10,1)**2*12
        if p[73]:
            assert p[73]==1 and not (p[14]or p[10]or p[20])
            q=math.lcm(q,math.factorial(upper));rolls+=1
        if p[99]:
            k=4 if (99,1)in self.tags else 3
            scale=math.lcm(*(math.perm(a,j)for a in range(1,upper+1)for j in range(1,min(k,a)+1)))
            q*=scale*scale*len(self.hp)**k
        if p[84]:q=math.lcm(q,unit(10,1));rolls+=4
        if p[75]:q=math.lcm(q,unit(10,1));rolls+=1
        if self.enemy==128:rolls+=1;q*=120
        if self.enemy==113:
            rolls=max(rolls,1)+1;q*=25
        return rolls,(6 if self.enemy==125 else 5 if self.enemy==118 else 4 if self.enemy in (117,119,129)else 2)*unit(upper,8 if self.x[139]else 7 if self.x[73] and p[60]else 6 if self.x[73]or self.x[74]or self.x[26]==16 else 5),q
class Machine:
    def __init__(self,ver='m1',cwd=None):
        self.d=J/'build'/ver
        self.meta=read(self.d/'meta.json')
        self.legacy=ver in ['m1','m2','cert1','m3']
        self.width=3+self.meta.get('state_bytes',32 if self.legacy else 48)
        exe=self.d/'math.exe'
        assert hashfile(exe)==self.meta['binary']
        self.p=subprocess.Popen([exe],cwd=cwd or self.d,stdin=-1,stdout=-1)
    def call(self,g,cmd,s,*args):
        assert not any(s[self.width:])
        s=s[:self.width]
        self.p.stdin.write((line([cmd,*g.code,*s,*args])+'\n').encode());self.p.stdin.flush()
        resp=self.p.stdout.readline().decode().strip()
        if not resp:raise ValueError((self.p.wait(),cmd,g.code,s,args))
        return resp.split()
    def menu(self,g,s):return list(map(int,self.call(g,'menu',s)))
    def step(self,g,s,a):
        cost,draw,turn,d,n,*rows=map(int,self.call(g,'step',s,a))
        stride=self.width+1
        assert n*stride==len(rows)and sum(rows[::stride])==d
        return cost,draw,turn,d,[(rows[i],tuple(rows[i+1:i+stride])+tuple(s[self.width:]))for i in range(0,len(rows),stride)]
    def solve(self,g,s,t,mode=0,limit=3000000,cap=300000,opening=0,witness='-'):
        if g.count[73] and (g.count[14]or g.count[10]or g.count[20]):
            # Chain of random draws with uncontrolled deck growth has no
            # certified global scale here. Keep the event-level oracle only.
            return dict(stop='chain-scale')
        r,b,c=g.units(t,s)
        base=(b*c**r)**t*b**opening*(1000 if mode==3 else 1)
        if max(b,c)>=1<<(128 if self.meta.get('wide') else 64) or (base*10**6).bit_length()>=64*self.meta['limbs']:return dict(stop='width')
        res=self.call(g,'solve',s,mode,t,r,b,c,limit,cap,opening,witness)
        if res[0]=='stop':return dict(stop=res[1])
        lo,hi,den,*tail=res
        assert int(den,16)==base
        q=dict(zip(['act','nodes','edges','leaves','memo','lookups','bags','proof','solve_ns','total','ns'],map(int,tail),strict=True))
        l=Fraction(int(lo,16),base);u=None if hi=='-'else Fraction(int(hi,16),base)
        assert u is None or l<=u
        return dict(q,lo=str(l),up='inf' if u is None else str(u),v=float(l),ub=None if u is None else float(u),den=str(base))
    def close(self):
        self.p.stdin.close()
        assert self.p.wait()==0
def prior(f,rank,group):
    p=J/f'ledger/{group}/{rank}.gz'
    if p.exists():f['prior_skills']=read(p)['skills']
    p=J/f'memory/{group}/{rank}.gz'
    if p.exists():
        r=read(p)
        f['prior_exhaust']=r['exhaust']
        f['prior_turns']=r['turns']
    return f
def real(rank,group='dev'):return prior(read(J/f'coverage/{group}/{rank}.gz')['init'],rank,group)
if __name__=='__main__':
    m=Machine(sys.argv[1])
    for k in [113,20297,10073,23281,18650]:
        g=Game(real(k));s=g.init
        a=m.menu(g,s)
        print(k,g.names,g.hp,[(g.label(i),len(m.step(g,s,i)[-1]))for i in a])
        for mode in (0,1,3):
            print(mode,m.solve(g,s,2,mode))
    m.close()
