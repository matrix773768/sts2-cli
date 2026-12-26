"""Slotted swarm oracle, normal A10. Exact player-turn enumeration, a rational
enemy kernel and a separate conditional draw kernel. Singletons by printed
class and level. Always discard Colorless and hold any Blade in this study.
"""
from pactqa5 import *
from typing import NamedTuple
from functools import lru_cache
from dataclasses import dataclass
import math
NAMES=['StrikeIronclad','DefendIronclad','Bash','AscendersBane','Anger','Uppercut','InfernalBlade','Fasten','PerfectedStrike','TwinStrike','Taunt','Clumsy']
COST=[1,1,2,9,0,2,9,1,2,1,1,9]
ATK={0,2,4,5,8,9}
TARGET=ATK|{10}
END=(-1,0)
DECK=[[k,int(k in ['PerfectedStrike','Uppercut'])]for k in NAMES[4:]]
class Rodent(NamedTuple):
    slot:int
    life:int
    maximum:int
    move:int
    weak:int=0
    vuln:int=0
    voice:int=0
    age:int=0
    called:bool=False
class Turn(NamedTuple):
    pack:tuple
    hand:tuple
    bag:tuple
    bin:tuple
    energy:int=3
    block:int=0
    frail:int=0
    fast:int=0
    first:bool=True
    attacked:bool=False
class Tables(NamedTuple):
    costs:tuple
    attack:tuple
    defend:tuple
    level:tuple
    art:bool
    candle:bool
def bag(cards):return tuple(sorted(NAMES.index(c['kind'])for c in cards))
def motion(e):
    if e['attack']:
        return {9:0,7:1}[e['attack'][0]]
    return {'Debuff':2,'Summon':3}[e['intent']]
def start(f):
    b=f['board'];cards=f['deck']
    costs=[9]*12;hit=[0]*12;guard=[0]*12;level=[None]*12
    assert not b['powers'] and ids(b)==('TwoTailedRat',)*3
    strikes=sum(bool(int(c['tags'][9:-1])&1)for c in cards)
    for c in cards:
        i=NAMES.index(c['kind'])
        assert level[i]in (None,c['level'])and not c['cost_modifiers']and not c['enchantments']
        level[i]=c['level'];hit[i]=c['damage']+int(i==8)*(2+c['level'])*strikes
        guard[i]=c['block']
        if i not in [3,6,11]:
            costs[i]=c['base_cost'];assert costs[i]>=0
    rel=dict(b['relics'])
    assert set(rel)<=set('BurningBlood StoneHumidifier MealTicket ArtOfWar Candelabra RegalPillow'.split())
    pack=tuple(Rodent(j+2,e['hp'],e['max_hp'],motion(e))for j,e in enumerate(b['enemies']))
    s=Turn(pack,bag(b['hand']),bag(c for c,n in b['bag']for _ in range(n)),())
    assert sorted(s.hand+s.bag)==list(bag(cards))
    return s,Tables(tuple(costs),tuple(hit),tuple(guard),tuple(level),'ArtOfWar'in rel,'Candelabra'in rel)
def legal(s,t):
    yield END
    for k in sorted(set(s.hand)):
        if k in [3,6,11]or t.costs[k]>s.energy:continue
        if k in TARGET:
            for i,r in enumerate(s.pack):
                if r.life:yield (k,i)
        else:yield (k,0)
def play_card(s,t,a):
    k,j=a
    h=list(s.hand);h.remove(k);r=s.pack[j];d=s.bin
    if k in TARGET:
        hit=t.attack[k]*(3 if r.vuln else 2)//2*(2 if k==9 else 1)
        hp=max(0,r.life-hit)
        vuln=(2+t.level[k]if k==2 else 1+t.level[k]if k in [5,10]else 0)
        r=r._replace(life=hp,vuln=(r.vuln+vuln)if hp else 0,weak=(r.weak+(1+t.level[k]if k==5 else 0))if hp else 0)
    guard=t.defend[k]+(s.fast if k==1 else 0)
    if s.frail:guard=guard*3//4
    if k!=7:d=tuple(sorted(d+(k,)*(1+(k==4))))
    return Turn(s.pack[:j]+(r,)+s.pack[j+1:],tuple(h),s.bag,d,s.energy-t.costs[k],s.block+guard,s.frail,
                s.fast+(4+2*t.level[k]if k==7 else 0),s.first,s.attacked or k in ATK)
def incoming(r):
    return (9 if r.move==0 else 7 if r.move==1 else 0)*(3 if r.weak else 4)//4 if r.life else 0
def cost(s):return max(0,sum(map(incoming,s.pack))-s.block)
def advance(s,t):
    frail=max(0,s.frail-1)+sum(r.move==2 for r in s.pack if r.life)
    discard=tuple(sorted(s.bin+tuple(k for k in s.hand if k not in (3,11))))
    return Turn(s.pack,(),s.bag,discard,3+2*(s.first and t.candle)+(t.art and not s.attacked),0,frail,s.fast,False,False)
def slots(old):
    alive=[r for r in old if r.life]
    if len(alive)==5 or not any(r.move==3 for r in alive):return [(old,None)]
    slot=max(set(range(5))-{r.slot for r in alive})
    choices=sorted(set(range(18,23))-{r.maximum for r in alive})
    i=next((j for j,r in enumerate(old)if r.life and r.slot>slot),len(old))
    return [(old[:i]+(Rodent(slot,h,h,-1),)+old[i:],i)for h in choices]
def common(r):
    return r._replace(weak=max(0,r.weak-1),vuln=max(0,r.vuln-1),
        age=min(2,r.age+(r.move>=0 and r.move!=3)),voice=3 if r.move==2 else max(0,r.voice-1),
        called=r.called or r.move==3)
def choices(r,can):
    if not r.life:return ((r,1),)
    q=common(r)
    allowed=[(q._replace(move=j),1)for j in range(3)if j!=r.move and not (j==2 and q.voice)]
    if can and q.age>=2 and not q.called:allowed.append((q._replace(move=3),9))
    return tuple(allowed)
@lru_cache(16000)
def enemy(pack):
    # Native resolves in roster order. Any other living caller with its old
    # or new intent still armed blocks the summon while this rat rolls.
    out=[];starts=slots(pack)
    def roll(arr,i,mass,open_board):
        if i==len(arr):
            out.append((arr,mass));return
        can=open_board and not any(x.life and x.move==3 for j,x in enumerate(arr)if i!=j)
        opts=choices(arr[i],can);den=sum(n for _,n in opts)
        for x,n in opts:roll(arr[:i]+(x,)+arr[i+1:],i+1,mass*Fraction(n,den),open_board)
    for arr,_ in starts:roll(arr,0,Fraction(1,len(starts)),len(arr)<6 and sum(r.life>0 for r in arr)<5)
    assert sum(w for a,w in out)==1 and len(out)==len({a for a,w in out})
    return tuple(out)
@lru_cache(12000)
def draws(b,r):
    prefix=()
    if len(b)<5:prefix,b,r=b,r,()
    n=min(5-len(prefix),len(b));freq=Counter(b);held=sorted(freq)
    den=math.comb(len(b),n);v=[]
    def rec(i,t,h,u,w):
        if i==len(held):
            if not t:v.append((tuple(sorted(h)),u,r,Fraction(w,den)))
            return
        k=held[i];m=freq[k]
        for j in range(min(m,t)+1):
            rec(i+1,t-j,h+(k,)*j,u+(k,)*(m-j),w*math.comb(m,j))
    rec(0,n,prefix,(),1)
    assert sum(q[-1]for q in v)==1
    return tuple(v)
def targetcheck(s,b):
    if len(s.pack)!=len(b['enemies']):return False
    for r,e in zip(s.pack,b['enemies']):
        if r.life!=e['hp']or r.maximum!=e['max_hp']:return False
        if r.life==0:continue
        if e['attack']!=([incoming(r),1]if r.move<2 else None):return False
        if r.move>=2 and e['intent']!=['Debuff','Summon'][r.move-2]:return False
        if dict(e['powers'])!=without_zero(dict(Weak=r.weak,Vulnerable=r.vuln)):return False
    return True
def handcheck(s,b):
    assert (s.block,s.energy)==(b['block'],b['energy']),(s.block,s.energy,b['block'],b['energy'])
    assert without_zero(dict(Frail=s.frail,Fasten=s.fast))==dict(b['powers']),(s.frail,s.fast,b['powers'])
    assert not b['top'] and not b['bottom']and not b['potions']and not b['choice']
    return s.hand==bag(b['hand']) and s.bin==bag(b['discard'])and s.bag==bag(c for c,n in b['bag']for _ in range(n))
def native(s,t,f):
    b=f['board']
    assert targetcheck(s,b)and handcheck(s,b)
    v={}
    for i,d in enumerate(f['detail']):
        if d=='EndTurn':v[END]=i;continue
        assert d.startswith('PlayCard')
        idx,*rest=map(int,re.findall(r'\d+',d))
        k=NAMES.index(b['hand'][idx]['kind'])
        if k==6:continue
        assert len(rest)==int(k in TARGET)
        v.setdefault((k,rest[0]if rest else 0),i)
    assert sorted(v)==sorted(legal(s,t))
    return v
def audit(s,t,y,h,a):
    taken=sum(max(0,i-j)for i,j in y['paid'])
    expected=cost(s)if a==END else 0
    assert taken==min(h,expected),(taken,h,expected)
    x=advance(s,t)if a==END else play_card(s,t,a)
    if 'board'not in y:
        assert h<=taken or not any(r.life for r in x.pack)
        return None,taken,Fraction(1),0
    b=y['board'];assert h-taken==b['hp']
    if a!=END:
        assert targetcheck(x,b)and handcheck(x,b),(x,[(v['hp'],v['attack'],v['powers'])for v in b['enemies']])
        return x,taken,Fraction(1),1
    wp=enemy(s.pack);wh=draws(x.bag,x.bin)
    q=[(p,w)for p,w in wp if targetcheck(x._replace(pack=p),b)]
    assert len(q)==1,(s.pack,[(v['hp'],v['attack'],v['intent'],v['powers'])for v in b['enemies']],len(q))
    p,w=q[0]
    u=[(h,d,r,m)for h,d,r,m in wh if handcheck(x._replace(hand=h,bag=d,bin=r),b)]
    assert len(u)==1
    h,d,r,m=u[0]
    return x._replace(pack=p,hand=h,bag=d,bin=r),taken,w*m,len(wp)*len(wh)
def run_swarm(p,inp,choose):
    f=p(**inp)[0];init=sha(raw(f));discard=None
    if f['board']['potions']:
        assert f['board']['potions']==['ColorlessPotion']
        [discard]=[j for j,v in enumerate(f['detail'])if v.startswith('DiscardPotion')]
        f=p(actions=[discard])[0]
        assert not f['paid']
    s,t=start(f);logs=[];loss=0;initial=f['board']['hp']
    for j in range(200):
        moves=native(s,t,f);a,note=choose(s,t,sorted(moves),j)
        y=p(actions=[moves[a]])[0]
        v,paid,w,n=audit(s,t,y,f['board']['hp'],a)
        logs.append(dict(s=[list(map(tuple,s.pack)),*s[1:]],a=a,idx=moves[a],quote=note,before=sha(raw(f)),after=sha(raw(y)),price=paid,mass=str(w),n=n))
        loss+=paid
        if v is None:
            assert y['settled']==(min(f['board']['max_hp'],initial-loss+6)if loss<initial else 0)
            return dict(initial=init,discard=discard,loss=loss,dead=int(initial==loss),events=logs)
        f=y;s=v
    raise RuntimeError('200')
def standard(sd,j):
    return dict(seed=seed(sd,0,0),init=True,control=dict(enc=IDS[21],remove=[0],add=DECK,
        relics=['Candelabra','ArtOfWar']if j%5 else [],potions=['ColorlessPotion']))
def test(tag,reps):
    p=Probe('g3');rng=random.Random(25634);seq=iter(itertools.islice(masters('development'),890,24100))
    bad=Counter();counts=Counter();summons=Counter();steps=0
    for j in range(reps):
        inp=prefix(21234)if j%7==0 else standard(next(seq),j)
        trace=[]
        def choose(s,t,v,i):
            if j%6==0 and s.first:a=END
            elif j%3==1 and any(k==7 for k,_ in v):a=(7,0)
            else:a=rng.choice(v if j%4==0 or len(v)==1 else v[1:])
            trace.append(a);return a,None
        try:
            z=run_swarm(p,inp,choose)
            counts.update('end'if k<0 else NAMES[k]for k,m in trace);summons[len(z['events'][-1]['s'][0])-3]+=1;steps+=len(trace)
        except (AssertionError,KeyError,IndexError,ValueError)as ex:
            fm=traceback.extract_tb(ex.__traceback__)[-1];err=f'{fm.name}/{fm.lineno}';bad[err]+=1
            z=dict(error=err,line=fm.line,detail=str(ex)[:1800],trace=trace)
            if sum(bad.values())<=4:print(j,err,fm.line[:76],str(ex)[:250],flush=True)
        store(f'rat/{tag}/{j:05}.gz',dict(inp=inp,out=z))
        if j%80==0:print(j,steps,sum(bad.values()),now(),flush=True)
    p.close();print(reps,steps,bad,summons,now(),flush=True)
    store(f'rat/{tag}.json',dict(at=now(),n=reps,steps=steps,counts=counts,summons=summons,bad=bad,src=hashfile(HOME/'rat5.py')))
if __name__=='__main__':test(sys.argv[1],int(sys.argv[2]))
