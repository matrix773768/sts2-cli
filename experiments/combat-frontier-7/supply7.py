"""Two-hand resource schedules on a public projection. Never used as actual transitions."""
from collections import Counter
from functools import lru_cache
from math import comb,fsum
from random import Random
from typing import NamedTuple

class Card(NamedTuple):
    cost:int
    hit:int=0
    guard:int=0
    expose:int=0
    hits:int=1
    gain:int=0
    delay:int=0
    bill:int=0
    expires:int=0

class Stock(NamedTuple):
    top:tuple=()
    mix:tuple=()
    bottom:tuple=()
    discard:tuple=()
    def loose(self):
        return Stock(mix=tuple(sorted(self.top+self.mix+self.bottom)),discard=self.discard)
    def forget(self,allcards):
        return Stock(mix=tuple(sorted(allcards)))
class Unit(NamedTuple):
    hp:int
    exposed:int=0
    strength:int=0
    weak:int=0
    dex:int=0
    frail:int=0
    clock:int=0
class Need(NamedTuple):
    incoming:int
    energy:int=3
    count:int=5
    block:int=0

def subtract(a,b):
    left=list(a)
    for item in b:left.remove(item)
    return tuple(left)

def split(mix,n):
    """Enumerate multiplicities, independent of physical slot identities."""
    groups=tuple(sorted(Counter(mix).items()))
    def visit(i,left,s,t,p):
        if not left:
            yield s,t+tuple(u for u,v in groups[i:]for _ in range(v)),p
            return
        if i==len(groups):return
        u,v=groups[i]
        for j in range(min(v,left)+1):
            yield from visit(i+1,left-j,s+(u,)*j,t+(u,)*(v-j),p*comb(v,j))
    yield from visit(0,n,(),(),1)
@lru_cache(12288)
def deal(z,n,samples=0,key=0):
    """Deal a hand without replacement, carrying the residual pile and discard condition.
    A known bottom is passed in draw order. There is at most one reshuffle per query.
    """
    ready=z.top[:n]
    if len(ready)==n:return ((tuple(sorted(ready)),z._replace(top=z.top[n:]),1.),)
    d=n-len(ready)
    pool=z.mix;bottom=z.bottom;discard=z.discard
    if d>=len(pool):
        ready+=pool
        k=min(len(bottom),n-len(ready))
        ready+=bottom[:k]
        if len(ready)==n or not discard:
            return ((tuple(sorted(ready)),Stock(bottom=bottom[k:],discard=discard),1.),)
        d=n-len(ready)
        pool=discard;bottom=discard=()
    d=min(d,len(pool));den=comb(len(pool),d)
    if samples and den>samples:
        rng=Random(key)
        counts=Counter(tuple(sorted(rng.sample(pool,d)))for _ in range(samples))
        drawn=((u,subtract(pool,u),count/samples)for u,count in counts.items())
    else:
        drawn=((u,v,count/den)for u,v,count in split(pool,d))
    out=tuple((tuple(sorted(ready+u)),Stock(mix=v,bottom=bottom,discard=discard),p)for u,v,p in drawn)
    assert abs(fsum(y for u,v,y in out)-1.)<1e-10
    return out

@lru_cache(65536)
def bundles(hand,energy,exposed,power,weak,dex,frail):
    """Ordered affordable subsets. Single-use slots. Prune dominated outcomes for identical carry."""
    options={(0,0,exposed,power,0,0):0}
    seen=set()
    for i,c in enumerate(hand):
        if c.cost>energy or c in seen:continue
        seen.add(c)
        hit=0
        if c.hit>0:hit=max(c.hit+power,0)* (3 if weak else 4)*(3 if exposed>0 else 2)//8*c.hits
        g=max(0,c.guard+dex)*(3 if frail else 4)//4 if c.guard else 0
        sub=bundles(hand[:i]+hand[i+1:],energy-c.cost,exposed+c.expose,power+c.gain,weak,dex,frail)
        for a,b,e,t,d,expiry,bill in sub:
            k=(a+hit,b+g,e,t,d+c.delay,expiry+c.expires)
            v=c.bill+bill
            if k not in options or v<options[k]:options[k]=v
    return tuple((*k,v)for k,v in options.items())

def build(hand,u,need):
    return bundles(hand,need.energy,u.exposed,u.strength,u.weak>0,u.dex,u.frail>0)
def costed(u,need,candidate,deadline=120):
    hit,guard,e,s,extra,expiry,bill=candidate
    if hit>=u.hp:return bill,None
    clock=u.clock
    if clock:
        clock+=extra-1
        if not clock:return deadline+bill,None
    return (bill+max(need.incoming-guard-need.block,0),
        Unit(u.hp-hit,max(0,e-1),s-expiry,max(0,u.weak-1),u.dex,max(0,u.frail-1),clock))

@lru_cache(65536)
def last(hand,u,need,carry):
    best=1.e9
    for hit,guard,e,s,d,expiry,bill in build(hand,u,need):
        if hit>=u.hp:v=bill
        elif u.clock and u.clock+d<=1:v=120+bill
        else:v=bill+max(need.incoming-guard-need.block,0)+carry*(u.hp-hit)
        if v<best:best=v
    return best
def schedule(z,u,needs,samples=0,carry=0.,key=976413):
    """Replan after the first deal, before seeing the conditional second hand."""
    n=needs[0];paired=len(needs)==2
    loss=can_kill=can_hold=joint=cover=delay=0.
    for hand,residue,p in deal(z,n.count,samples,key):
        choices=build(hand,u,n)
        hit=guard=both=longer=False
        best=1.e9
        if paired:
            after=residue._replace(discard=tuple(sorted(residue.discard+hand)))
            next_deals=deal(after,needs[1].count,samples,key+57287)
        for plan in choices:
            a,b,_,_,d,_,bill=plan
            hit|=a>=u.hp
            guard|=b+n.block>=n.incoming
            both|=a>=u.hp and b+n.block>=n.incoming
            longer|=bool(d)
            paid,res=costed(u,n,plan)
            if paid>=best:continue
            if res:
                if paired:paid+=fsum(weight*last(menu,res,needs[1],carry)for menu,_,weight in next_deals)
                else:paid+=res.hp*carry
            best=min(best,paid)
        loss+=p*best
        can_kill+=p*hit;can_hold+=p*guard;joint+=p*both;cover+=p*(hit or guard);delay+=p*longer
    return dict(loss=loss,kill=can_kill,hold=can_hold,both=joint,avoid=cover,extend=delay)

def project_card(c):
    name=c['kind'];u=int(c['level']>0)
    cost=c['cost']
    if cost<0:return Card(99)
    damage=c['damage']if c['card_type']=='Attack'else 0
    hits={'TwinStrike':2,'Pummel':4+u,'Thrash':2,'FightMe':2}.get(name,1)
    expose={'Bash':2+u,'Thunderclap':1,'Uppercut':1+u,'Shockwave':3+2*u,'Taunt':1+u}.get(name,0)
    gain={'Inflame':2+u,'SetupStrikeCard':2+u,'FightMe':3+u}.get(name,0)
    delay=int(name=='FranticEscape')
    if not any([damage,c['block'],expose,gain,delay]):return Card(99)
    return Card(cost,damage,c['block'],expose,hits,gain,delay,{'Hemokinesis':2,'Breakthrough':1}.get(name,0),
        gain if name=='SetupStrikeCard'else 0)

def native(b):
    """Single aggregate demand. A stress test, not a claim that a terminal follows a projected kill."""
    assert not b.get('terminal') and b['phase']=='PlayerTurnStart'
    enemies=[e for e in b['enemies']if e['hp']>0]
    if not enemies:return None
    player=dict(b['powers']);ep=[dict(e['powers'])for e in enemies]
    raw=sum(e['hp']+e['block']for e in enemies)
    pressure=sum(max(0,(e['attack']or [0,0])[0])*(e['attack']or [0,0])[1]for e in enemies)
    stock=Stock(tuple(map(project_card,b['top'])),
        tuple(sorted(project_card(c)for c,n in b['bag']for _ in range(n))),
        tuple(map(project_card,reversed(b['bottom']))),tuple(sorted(map(project_card,b['discard']))))
    unit=Unit(raw,min(x.get('Vulnerable',0)for x in ep),player.get('Strength',0),player.get('Weak',0),
        player.get('Dexterity',0),player.get('Frail',0),max(x.get('Sandpit',0)for x in ep))
    # Only the first pressure is observed in this conditional world. The second
    # is a stress scenario fixed independently of the real future.
    budget=b['max_energy']
    if not 1<=budget<=6:return None
    return stock,unit,(Need(pressure,budget),Need(18,budget))

def reset():
    for f in (deal,bundles,last):f.cache_clear()
