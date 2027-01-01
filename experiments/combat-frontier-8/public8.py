"""Projection from public pre-deal boards. No repository, paths, tickets or score data."""
import importlib.util
from pathlib import Path
_spec=importlib.util.spec_from_file_location('frontier_wire',Path(__file__).with_name('wire8.py'))
w=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(w)
from collections import Counter
from statistics import fmean
from time import perf_counter_ns
import subprocess,hashlib
class Outside(ValueError):pass
def require(q,why):
    if not q:raise Outside(why)
def parse(c,many):
    k=c['kind'];u=int(c['level']>0);cost=c['cost']
    hits={'TwinStrike':2,'Pummel':4+u,'Thrash':2,'FightMe':2,'Dismantle':2,'SwordBoomerang':3+u}.get(k,1)
    area=k in ('Cleave','Thunderclap','Breakthrough','Whirlwind','Shockwave','Immolate','Reaper') or c.get('target')=='AllEnemies'
    v={'Bash':2+u,'Thunderclap':1,'Uppercut':1+u,'Shockwave':3+2*u,'Taunt':1+u}.get(k,0)
    power={'Inflame':2+u,'SetupStrikeCard':2+u,'FightMe':3+u}.get(k,0)
    drain=k in ('Inflame','Impervious','Pummel','Shockwave')or 'Exhaust'in str(c.get('keywords',''))
    attack=max(0,c['damage'])if c['card_type']=='Attack'else 0
    block=max(0,c['block'])
    if cost<0 or cost>6 or many and k=='SwordBoomerang' or not any((attack,block,v,power)):return w.Card(99)
    return w.Card(cost,attack,block,hits,v,power,drain,k in ('PommelStrike','ShrugItOff')and cost>=1,k=='Headbutt'and cost>=1,
        area,k=='Dismantle',{'Hemokinesis':2,'Breakthrough':1}.get(k,0),k=='SetupStrikeCard')
def attack(e):
    x=e['attack'] or (0,0)
    return max(0,x[0])*x[1]
def decode(b,axis=()):
    require(not b.get('terminal')and b['phase']=='PlayerTurnStart'and not b.get('choice')and not b.get('play'),'boundary')
    require(not b['hand'],'retained or interrupted hand')
    en=[e for e in b['enemies']if e['hp']>0]
    require(en and all(e['hp']<1000000 for e in en),'phase')
    require(len(en)<=2,'crowd')
    require(not b['block']or (b.get('round',0)>1 and 'Barricade'not in dict(b['powers'])),'carried block')
    require(1<=b['max_energy']<=5,'energy')
    top=b['top'];bot=b['bottom'][::-1]
    require(len(top)+len(bot)<=8,'order width')
    cards=list(top)+[c for c,n in b['bag']for _ in range(n)]+bot
    allcards=cards+list(b['discard'])
    require(len(allcards)<=50,'deck width')
    unknown=set();many=len(en)>1
    def desc(c):
        k=c['kind']
        x=parse(c,many);f=k in ('AscendersBane','Dazed')
        if k not in ('StrikeIronclad','DefendIronclad','Bash','PommelStrike','IronWave','AscendersBane','ShrugItOff',
                     'Inflame','Impervious','Bludgeon','Dismantle','SwordBoomerang','Headbutt','TwinStrike','Cleave','Dazed','Wound') or (
                     k=='SwordBoomerang' and many or k=='PommelStrike'and c['level']>0 or c.get('cost_modifiers') or c.get('enchantments') or c.get('replay')):
            unknown.add(k)
        return x,f
    labels=list(axis)
    for d in sorted(set(map(desc,allcards))):
        if d not in labels:labels.append(d)
    require(0<len(labels)<=21,'types')
    def ids(seq):return [labels.index(desc(c))for c in seq]
    active=w.pack(i for i in ids(allcards)if not labels[i][1])
    bag=w.pack(ids(cards))
    def pair(f):return tuple(map(f,en))+(0,)*(2-len(en))
    user=dict(b['powers'])
    q=dict(pool=tuple(x for x,f in labels),active=active,bag=bag,top=ids(top),bottom=ids(bot),
           hp=pair(lambda e:e['hp']),v=pair(lambda e:max(0,dict(e['powers']).get('Vulnerable',0))),
           vanish=sum(63<<(6*i)for i,(_,f)in enumerate(labels)if f),power=user.get('Strength',0),
           energy=b['max_energy'],weak=max(user.get('Weak',0),0),frail=max(user.get('Frail',0),0),dex=user.get('Dexterity',0))
    require(max(q['hp'])<5000 and max(*q['v'],q['weak'],q['frail'])<100 and abs(q['power'])<500,'overflow')
    due=pair(attack);shield=pair(lambda e:e['block'])
    missing=dict(cards=sorted(unknown),powers=sorted(set(user)-{'Strength','Dexterity','Weak','Frail'}),
      enemy=[sorted(set(dict(e['powers']))-{'Vulnerable'})for e in en],kinds=[e['kind']for e in en],
      relics=[k for k,v in b.get('relics',[])],potions=len(b.get('potions',[])))
    return q,(*due,*shield,0),missing
def scenario(q,first,horizon):
    # Public stress path only. Recur every other turn with a small escalation.
    # Recovery hands receive 60% of observed attack, idle targets get delayed pressure.
    plan=[first];n=sum(h>0 for h in q['hp'])
    for t in range(1,horizon):
        inc=[]
        for x,life in zip(first,q['hp']):
            if not life:inc.append(0);continue
            typical=max(5,16//n)
            raw=x or typical
            inc.append((raw if bool(t%2)==(x==0) else (raw*3+typical)//5)+t//2)
        plan.append((*inc,0,0,0))
    return plan
def wire(b,kind='full',horizon=4,samples=2,limit=1200,shift=32768,axis=(),calendar=None,**opts):
    q,first,loss=decode(b,axis)
    if calendar is None:
        p=scenario(q,first,horizon)
        opts=dict(tail=.16,fixed=0.,**opts)
    else:
        assert first==calendar[0];p=calendar
    if kind=='shared':
        # Redistribute candidate's surviving stock without preserving its zones.
        # Hold active draw, conversion, detail length and horizon fixed.
        q.update(top=(),bottom=(),bag=q['active']+(q['vanish']&q['bag']))
    args=dict(samples=samples,shift=shift,limit=limit,detail=2,
              draws=1,blur=kind=='blur')
    args.update(opts)
    return w.line(pressure=p,**q,**args),loss
class Pipe:
    def __init__(self,exe):
        self.proc=subprocess.Popen([exe],stdin=-1,stdout=-1,stderr=-1)
        self.memo={};self.n=0;self.ns=0;self.calls=0
    def ask(self,s):
        self.calls+=1
        if s in self.memo:return self.memo[s]
        p=self.proc;t=perf_counter_ns()
        p.stdin.write(s.encode());p.stdin.flush()
        line=p.stdout.readline().decode().strip()
        if not line:raise ValueError((s,p.stderr.read()[:400]))
        val=line.split();assert val[0]=='V'and p.stdout.readline()==b'.\n'
        cost=None if val[2]=='true'else float(val[1])
        out=[cost,int(val[3]),int(val[4]),int(val[5])]
        if len(self.memo)>=4096:self.memo.clear()
        self.memo[s]=out
        self.n+=1;self.ns+=perf_counter_ns()-t
        return out
    def close(self):
        self.proc.stdin.close();assert self.proc.wait()==0
def one(pipe,column,kind,**opts):
    if column['hp']is not None:return dict(score=column['hp'],terminal=True)
    b=column['bound']
    try:raw,gap=wire(b,kind,**opts)
    except Outside as x:return dict(score=None,reason=str(x))
    cost,steps,trials,memo=pipe.ask(raw)
    return dict(score=b['hp']-cost if cost is not None else None,reason='limit'if cost is None else '',
        due=cost,states=steps,plans=trials,cache=memo,gap=gap,wire=hashlib.sha256(raw.encode()).hexdigest())
