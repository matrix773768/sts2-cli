"""Offline feasible witnesses on an explicitly restricted action set.

Keep every physical card and all post-action effects. Never play excluded
classes, even when they would be legal. All excluded classes have identical
dynamics in hand at turn end, on shuffle and on draw. Their only direct
interaction retained here is the deck-wide Strike count.
"""
from batch5 import *
from reach5 import *
import mathbuild
import accelerate5
BASE={0,1,2,3,25,33,35,36}
EXTRA=[13,4,23,39,12,26,11,5,17,8,24,47,38,28,15,32,41]
TARGETS=[11345,18650,19929,32329,15490,6570,14170,12137,5954,15498,5946,32337,18002,593,23434,28066,5938,28738,28850,28842,27978,22354]
def compile_group(w):
    raw_base=mathbuild.generate
    def generate(n,modules):
        body=raw_base(n,modules)
        # Both readers enforce the reduced menu. 25 (generated status)
        # stays a normal physical card. 99 is the never-played union.
        for a,b in [
            ('if ethereal(c)||locked(g,s,c)','if matches!(c.kind,25|99)||ethereal(c)||locked(g,s,c)'),
            ('!matches!(c.kind,3|33|36)','!matches!(c.kind,3|25|33|36|99)')]:
            assert body.count(a)==1
            body=body.replace(a,b)
        return body
    mathbuild.generate=generate
    try:accelerate5.compile_cache('sub'+str(w),w,15,True)
    finally:mathbuild.generate=raw_base
def plan(k,f,level):
    orig=Game(f);desired=set(BASE)
    extras=[v for v in EXTRA if orig.count[v]]
    # Keep potions with simple effects in the richer portfolios only.
    pot=orig.x[26] if level>0 and orig.x[26]in (1,2,3,4,6,7,11,12,14)else 0
    desired.update(extras[:level])
    return dict(ids=sorted(desired),pot=pot)
class Quotient:
    def __init__(self,f,target):
        o=Game(f)
        self.o=o;self.pick=target
        self.n=o.n;self.enemy=o.enemy
        self.strikes=o.strikes
        self.carry=[]
        for i,c in enumerate(o.data):
            if c[0]in target['ids']:self.carry.append(i)
        dead=[i for i in range(len(o.data))if i not in self.carry]
        # No carry-over markers, ethereal or self-triggering hand effects
        # are lost by aggregation. In particular, inactive powers are cards.
        assert all(o.data[i][0]in set(range(4,50))-set([25,33,36]) for i in dead)
        self.labels=[self.carry.index(i)if i in self.carry else len(self.carry)for i in range(len(o.data))]
        self.data=[o.data[j]for j in self.carry]+([(99,0,0,0,0,0)]if dead else [])
        self.names=[o.names[j]for j in self.carry]+(['idle']if dead else [])
        assert all(k in BASE.union(EXTRA)or k==99 for k,*_ in self.data)
        self.tags=[v[:2]for v in self.data]
        self.code=[o.enemy,len(self.data),o.strikes,*sum(map(list,self.data),[])]
        self.smask=[0,0]
        for j,i in enumerate(self.carry):
            self.smask[j//8]|=(((o.x[42+i//8]>>(i%8))&1)<<(j%8))
        self.init=self.encode(o.init);self.x=list(self.init[3:]);self.start=self.encode(o.start)
        assert not self.x[23] and not self.x[24] and not self.x[38]
        assert self.x[73]<=4 and not self.x[76]
        assert all(c['affliction']=='None'and not c['replay'] for c in f['deck'])
        if self.x[26]==14:assert all(c[0]not in (6,26,48)for c in self.data)
    def encode(self,s):
        def group(b):
            return sum(((b>>(8*i))&255)<<(8*j)for i,j in enumerate(self.labels))
        x=list(s[3:]);x[42:44]=self.smask
        if self.pick['pot']==0:x[26]=0
        if self.o.count[27]:x[37]=0
        for slot in (23,24,27,38,52,53,54,55,56):assert x[slot]==0
        return (group(s[0]),group(s[1]),group(s[2]),*x)
    def lift(self,a):
        if a==0 or a>=82:return a
        assert 1<=a<=64
        return 1+4*self.carry[(a-1)//4]+(a-1)%4
    def units(self,t,s=None):
        n=self.n
        if self.enemy==108:n+=5
        if self.enemy==106:
            n+=len(self.o.hp)*((t+1)//2)
            if s is not None:
                j=[v[0]for v in self.data].index(25)
                n+=sum((b>>(8*j))&255 for b in s[:3])
        deal=2*unit(n,6 if self.x[74]else 5)
        return (1,deal,25)if self.enemy==113 else (0,deal,1)
def init_batch(tag):
    jobs=[]
    for k in TARGETS:
        f=real(k)
        used=set()
        for i in [1,0,2]:
            v=plan(k,f,i)
            if sha(raw(v))in used:continue
            g=Quotient(f,v);used.add(sha(raw(v)))
            jobs.append(dict(k=k,level=i,start=sha(raw(f)),action_set=v,code=g.code,names=g.names))
    store(f'subsets/{tag}/plan.json',dict(at=now(),jobs=jobs,objective='one complete feasible policy per action restriction, no inference of full optimality',modules=hashfile(HOME/'subset5.py')))
    print(len(jobs),now())
