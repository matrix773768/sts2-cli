from bridge4 import *
from dataclasses import dataclass,replace
# topic: powered strike, printed guard, exhaust, block gained, self-HP loss, pulse, echo, start, finish, secondary damage
HIT,WARD,BURN,GAIN,HURT,PULSE,ECHO,BEGIN,END,SHOT=range(10)
ADD,ARM,FIRE,RELAY=1,2,3,4
# KIND 0 player 1 card 2 power 3 relic 4 enemy. program 0 empty 1..5 hits 6 per skill 7 ward 8 sweep 9 pulse
# static = kind,program,exhaust,watch (-1 inert),phase (0 pre),op,opposite,limited
INERT=(0,0,0,-1,0,0,0,0)
@dataclass(frozen=True)
class Entity:
 slot:int
 owner:int
 grammar:tuple
 level:int=0
 active:int=1
 charges:int=1
 order:int=0
 def snapshot(self):return self.__dict__.copy()
 def update(self,**delta):return replace(self,**delta)
 def encode(self,api):return api.encode(self.grammar)
 def act(self,api,n):
  if self.grammar[0]!=1 or not self.active:return None
  return api.act(self.grammar,n)
 def respond(self,api,event):
  t,ph,who=event
  return api.respond(self.grammar,t,ph,int(who!=self.owner),self.active,self.charges)
 def archive(self,*anonymous):
  return {'grammar':self.grammar,'observations':anonymous}
def observer(slot,topic,op,amount,active=1,owner=0,opposite=0,limited=0,kind=2,phase=None):
 if phase is None:phase=int(topic not in (HIT,WARD))
 return Entity(slot,owner,(kind,0,0,topic,phase,op,opposite,limited),amount,active,1,slot)
@dataclass(frozen=True)
class Scene:
 units:tuple
 energy:int
 block:int
 hp:int
 shield:int
 cost:int
 magnitude:int
 draw:int
 skills:int
 hand:tuple
 actor:int=1
 def packed(self):return [self.energy,self.block,self.hp,self.shield,self.cost,self.magnitude,self.draw,self.skills,self.hand,self.actor,[e.snapshot()for e in self.units]]
 def shift(self,n):
  return replace(self,actor=self.actor+n,hand=tuple(i+n for i in self.hand),units=tuple(replace(e,slot=e.slot+n)for e in self.units[::-1]))
def cardgram(p,b):return (1,p,int(b),-1,0,0,0,0)
def fixture(hand):
 return [Entity(10,0,INERT),Entity(11,1,(4,*INERT[1:])),*[Entity(i,0,cardgram(0,0))for i in hand]]
NAMES=dict(S='Exterminate Peck Maul Flechettes KinglyKick Pounce TheChariot RocketPunch',D='Melancholy Equilibrium HandTrick ToricToughness MinionSacrifice GatherLight Patter Glitterstream',F='Backstab MinionDiveBomb Shatter Slimed Soul SkyShot MinionSacrifice Hologram',A='Backstab MinionDiveBomb Shatter Slimed Soul SkyShot MinionSacrifice Hologram',P='Backstab Shatter Slimed Soul',J='Backstab Soul SkyShot FiendFire')
PRIMARY=[(g,c)for g in 'SDFA' for c in NAMES[g].split()]
EXTRA=[(g,c)for g in 'PJ'for c in NAMES[g].split()]
PILOT=[('S','TwinStrike'),('D','DefendIronclad'),('F','Shiv'),('A','Shiv'),('P','Shiv'),('J','Shiv')]
def oldpairs():
 v=set(map(tuple,read(PARENT/'syntax.json')['forbid']))
 r=read(P/'prelock.json')['real']
 for k in 'K Z X PK PZ'.split():v.update((f,c)for f,s,c in r[k])
 for root,fn,f,c in [(PARENT,'matrix','family','actor'),(G,'pairs_all','g','c')]:
  v.update((z[f],z[c])for z in csv.DictReader((root/f'tables/{fn}.csv').open(encoding='utf-8-sig'))if z.get('synthetic','0')=='0')
 return v
def program(c,u):
 r=CAT[c]['forms'][u]
 return dict(Exterminate=4,Peck=3+u,Maul=2,TwinStrike=2,Flechettes=6,FiendFire=8,Conflagration=4+u).get(c,1 if r['attack']else 7 if r['block']else 0)
def rawscene(c,u,hand,e,b,h,m,mods,old=False):
 ids=tuple(range(2,len(hand)+2));r=CAT[c]['forms'][u];g=cardgram(program(c,u),r['exhaust'])
 units=fixture(ids)+[Entity(1,0,g)]
 for i,(t,o,v) in enumerate(zip([HIT,WARD,BURN,BURN,GAIN],[ADD,ADD,ARM,FIRE,FIRE],mods)):
  if v:units.append(observer(20+i,t,o,v,kind=3 if i==3 else 2))
 if not old:units.extend([observer(25,HURT,ADD,1),observer(26,BURN,ARM,mods[5],owner=1)])
 return Scene(tuple(units),e,b,h,m,r['cost'],r['attack']or r['block'],dict(Soul=2+u,Slimed=1,RocketPunch=1+u).get(c,0),sum(CAT[k]['forms'][0]['kind']=='Skill'for k in hand),ids)
def real(g,c,i,pilot=False):
 # deterministic prospective strata. Reuse one environment per i across card families.
 rng=random.Random((440100 if pilot else 491100)+i)
 u=i%2;t=(i//2)%2
 h=rng.randint(2,18)if i%8<3 else rng.randint(19,97)
 m=rng.randint(0,16);b=rng.randint(0,15);e=rng.randint(4,7)
 n=(i//8)%4
 hs=['Wound','Dazed','Injury','Writhe','AscendersBane','StrikeDefect','StrikeIronclad']
 hand=[rng.choice(hs)for _ in range(n)]
 if c=='Flechettes':hand[:(i//32)%(n+1)]=['DefendSilent']*((i//32)%(n+1))
 if n>=2 and i%5==0 and c!='Flechettes':hand[-1]=hand[-2]
 if pilot:hand=['Clumsy']*n
 rows=[]
 for on in range(2):
  s=d=f=a=j=0
  if g=='S':s=on*(2+t);d=2
  if g=='D':d=on*(2+t);s=3
  if g in 'FPJ':f=on*(3+t)
  if g in 'AP':a=on*3
  if g=='J':j=5+2*((i//4)%2)
  if g in 'SD'and not CAT[c]['forms'][u]['exhaust']:a=3
  mods=[s,d,f,a,j,2]
  rows.append((rawscene(c,u,hand,e,b,h,m,mods),command(99000+i if pilot else 451000+i,c,u,hand,e,b,h,m,mods)))
 return rows
def synth(t,i,pilot=False):
 # Relational, not mere mirror. Two pulse requests; relay emits one echo to its own side.
 rng=random.Random((997770 if pilot else 671103)+i)
 a,b,x,y,k,p=[t>>j&1 for j in range(6)]
 n=i%4;ids=tuple(range(2,n+2))
 z=[rng.randint(1,15)for _ in range(3)]
 # both sides can attack each other in synthetic domain
 units=fixture(ids)+[Entity(1,0,cardgram(9,0)),observer(32,ECHO,FIRE if k else ARM,z[1],owner=b,opposite=a^b,limited=y,kind=4 if b else 2),
  observer(33,PULSE,ARM,z[2],active=p,kind=3),observer(34,PULSE,RELAY,1,owner=1),observer(35,ECHO,FIRE,7,phase=0),observer(36,GAIN,FIRE,9,active=0)]
 if pilot:units=[v for v in units if v.slot not in (32,33)]+[observer(32,ECHO,ARM,z[2],kind=3,owner=a)]
 r=Scene(tuple(units),3,rng.randrange(12),rng.randrange(2,66),rng.randrange(13),1,1,0,0,ids)
 return [replace(r,units=(*r.units,observer(31,PULSE,RELAY,1,on,a,a,x,kind=4 if a else 2)))for on in (0,1)]
def groups():return PRIMARY+EXTRA+[('Y',i)for i in range(64)]
def panel(g,c,n=256,pilot=False):
 if g=='Y':return [synth(c,i,pilot)for i in range(n)],[]
 rows=[real(g,c,i,pilot)for i in range(n)]
 return [[s for s,_ in row]for row in rows],[r for row in rows for _,r in row]
