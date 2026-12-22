"""Induce an observable transition from repeated endpoint probes. No hidden name input."""
from lab import *
from itertools import product
from functools import lru_cache
F=D/'latent'
TRAIN_NAMES='Bash Tremble Taunt RageCard Anger Prowess IronWave'.split()
NEW='Assassinate Break Squash Putrefy Expose Fear HighFive StrikeDefect DefendDefect GoForTheEyes Predator Breakthrough Hemokinesis DefendRegent'.split()
PROBE='Thunderclap Uppercut Dominate'.split()
CHECK='StrikeSilent DefendSilent Maul Exterminate Peck Inflame Deflect ShrugItOff Dash Anger Impervious Shiv Backstab'.split()
READ=[('DefendIronclad',0),('StrikeIronclad',1),('TwinStrike',0),('StrikeIronclad+',3),('DefendIronclad+',3),('TwinStrike+',2),('IronWave',4),('StrikeIronclad',0)]
def keys(names):
    return [k+'+'*u for k in names for u in (0,1)]
# null, attack/any addition, per-hit addition, extra block, rational scalings
def language():
    out=[('id',0,1,'none')]
    for gran in ('extra','hit','guard'):
        out.extend((gran,i,1,'none')for i in range(1,11))
    import math
    for rounding in ['floor','nearest','ceil']:
        for gran in ('per','aggregate'):
            out.extend((gran,p,q,rounding)for q in range(2,7)for p in range(q+1,2*q+1)if math.gcd(p,q)==1)
    return out
LIB=language()
def apply(rule,hit,times):
    gran,p,q,r=rule
    if times==0:return 0,0
    if gran=='extra':return hit*times+p,0
    if gran=='hit':return (hit+p)*times,0
    if gran=='guard':return hit*times,p
    if gran=='id':return hit*times,0
    count=times if gran=='per'else 1
    value=hit if gran=='per'else hit*times
    offset=0 if r=='floor'else q//2 if r=='nearest'else q-1
    return count*((p*value+offset)//q),0
def outputs(face,s,times):
    return np.array([apply(r,face+s,times)for r in LIB])
def select(logs,prior=()):
    # Minimize the number of observed endpoint pairs in error first, then residual.
    count=np.zeros(len(LIB),np.int32);delta=count.copy()
    for face,s,times,dmg,guard in logs:
        gap=np.abs(outputs(face,s,times)-np.array([dmg,guard]))
        count+=np.any(gap>0,1)
        delta+=gap.sum(1)
    tie=np.array([list(prior).count(i)for i in range(len(LIB))])
    order=np.lexsort((np.arange(len(LIB)),-tie,delta,count))
    choice=int(order[0])
    return choice,int(count[choice]),[int(i)for i in order if count[i]==count[choice]and delta[i]==delta[choice]]
def ask_order(deck,prior):
    # Select witnesses before ANY new-entity labels. Resolve aliases using most common prior classes first.
    ids=sorted(set(prior));points=np.ones((len(LIB),len(LIB)),bool)
    order=[]
    for t in range(len(READ)):
        vals=[]
        for i,(name,s)in enumerate(READ):
            if i in order:continue
            info=deck[name];z=outputs(info[2],s,info[6])
            mask=(z[:,None]!=z[None]).any(2)
            gain=mask&points
            a=int(gain[ids][:,ids].sum())
            vals.append(((a,int(gain.sum()),-i),i,mask))
        _,j,cond=max(vals,key=lambda v:v[0])
        points&=~cond;order.append(j)
    return order
def prefix_transition(state,c,cause):
    code,cost,hit,guard,_,kind,times=c
    en,hp,armor,block,strength,dex,dep,when=state
    excited=LIB[dep]if when else LIB[0]
    damage,bonus=apply(excited,hit+strength,times)
    if kind=='Attack'and when==1:when=0
    if hit:hp=max(0,hp-max(0,damage-armor));armor=max(0,armor-damage)
    if guard:block+=guard+dex
    block+=bonus
    if cause is not None:
        dep,when,diff=cause;strength+=diff[0];dex+=diff[1]
    return (en-cost,hp,armor,block,strength,dex,dep,when)
def alternatives(x,hand,t,a,cause):
    # One unknown prefix card can be played at any step. Batch excludes other latent effects.
    out={}
    def dfs(state,k):
        value=x[1]-state[1]-2*max(t-state[3],0)*int(state[1]>0)
        out[k]=(value,state[:6])
        if state[1]==0:return
        for i,c in enumerate(hand):
            if str(i+1)in k or c[1]>state[0]:continue
            local=cause if i==a else None
            if i!=a:
                code=str(c[0])
                if code in known_delta():local=(state[6],state[7],known_delta()[code])
            nxt=prefix_transition(state,c,local)
            dfs(nxt,k+str(i+1))
    dfs(tuple(x[:6])+(0,0),'')
    return out
@lru_cache(None)
def known_delta():return js(D/'turn/learned4.json')['chosen']['buff']
