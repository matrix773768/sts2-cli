"""Finite-turn menu control. The whole encounter solver stays unchanged.
Only the loss until the end of the nth enemy phase counts in this study."""
from delay5 import *
import mathbuild
from fractions import Fraction as F
from math import comb
from resource5 import ram
def build(tag):
    origin=mathbuild.generate
    def generate(n,modules):
        code=origin(n,modules)
        assert code.count('}else{UNPROVEN}')==1 and code.count('if dt==0{return Err("bad-horizon")}')==1
        return code.replace('}else{UNPROVEN}','}else{FREE}').replace('if dt==0{return Err("bad-horizon")}','if dt==0{return Ok(())}')
    mathbuild.generate=generate
    mathbuild.build(tag,16)
def law(values,secondary=False):
    skip=values['Skip'];nb=len(values)-1
    assert nb==33
    arr=sorted((min(skip,v),k)for k,v in values.items()if k!='Skip')
    d=comb(nb,3)
    if secondary:
        # Alternative summation over threshold counts using intervals.
        start=F();result=F()
        for top in sorted({v for v,k in arr}):
            result+=(top-start)*comb(sum(int(v>=top)for v,k in arr),3)
            start=top
    else:result=sum(v*comb(nb-i-1,2)for i,(v,k)in enumerate(arr))
    return result/d
def identity(t,s):return sha(raw([t,list(map(str,s))]))
def key(s):return list(map(str,s))
def done(s):return not(any(s[3:6])or s[60])
class Prefix:
    def __init__(self,frame,m,verify=False,cap=4400000):
        self.m=m;self.u=Delayed(frame);self.memo={};self.verify=verify;self.stats=Counter();self.cap=cap
        self.after={};self.nodes=0
    def resolve(self,g,s,t):
        k=(tuple(g.code),s,t)
        if k in self.after:return self.after[k]
        if self.verify:
            # Independent minimum, no use of a full-policy upper plan.
            r,b,c=g.units(t,s)
            a=self.m.call(g,'floor',s,t,r,b,c,self.cap,420000,0)
            if a[0]=='stop':raise RuntimeError(a)
            val=F(int(a[0],16),int(a[1],16));self.stats['child_visits']+=int(a[3]);self.stats['search_ns']+=int(a[5])
            act=None
        else:
            q=self.m.solve(g,s,t,0,self.cap,420000)
            if 'lo'not in q:raise RuntimeError(q)
            assert q['lo']==q['up']
            val=F(q['lo']);act=q['act']
            self.stats['child_visits']+=q['nodes'];self.stats['search_ns']+=q['solve_ns']
        self.stats['children']+=1
        self.after[k]=val,act
        return val,act
    def solve(self,s,t):
        if (s,t)in self.memo:return self.memo[s,t]['cost']
        g=self.u.host;self.stats['prefix_nodes']+=1
        if self.stats['prefix_nodes']%100==0:
            assert left()>2800
            safe()
        costs={};choices={}
        # Keeping this potion has no penalty or passive effect. Explicit
        # discard is also represented by the skip child.
        order=self.m.menu(g,s)
        values={}
        if not self.verify:order=[OFFER,*order]
        else:order=[*order[::-1],OFFER]
        for a in order:
            if a==OFFER:
                for name in (['Skip',*sorted(catalog(),reverse=self.verify)]):
                    child,x=self.u.cast(s,name)
                    values[name],choices[name]=self.resolve(child,x,t)
                costs[OFFER]=law(values,self.verify)
                costs[PASS]=values['Skip']
            else:
                cost,draw,end,d,rows=self.m.step(g,s,a)
                self.stats['prefix_edges']+=1
                assert end or not draw
                v=F(cost)
                if not end or t>1:
                    for w,x in (rows[::-1]if self.verify else rows):
                        if not done(x):v+=F(w,d)*self.solve(x,t-end)
                costs[a]=v
        best=min(costs,key=lambda a:(costs[a],a==PASS,a==OFFER,a))
        self.memo[s,t]=dict(cost=costs[best],action=best,values=values,children=choices,detail=costs)
        return costs[best]
    def dump(self):
        return {identity(t,s):dict(s=key(s),t=t,a=q['action'],v=str(q['cost']),detail={str(k):str(v)for k,v in q['detail'].items()},
                offered={k:str(v)for k,v in q['values'].items()},suffix=q['children'])for (s,t),q in self.memo.items()}
def proof(tag,ver,k,t,cap=4400000):
    fr=real(k);m=Machine(ver)
    try:
        for verify in [False,True]:
            z=Prefix(fr,m,verify,cap);s=z.u.start
            old=stamp(m)
            ans=z.solve(s,t);b=stamp(m);a=z.memo[s,t]
            print(k,verify,len(z.memo),ans,float(ans),'drink',float(a['detail'][OFFER]),'discard',float(a['detail'][PASS]),a['action'],z.stats,(b[0]-old[0])/1e9,now(),flush=True)
            dst=J/f'delayed/{tag}/{k}-{t}-{int(verify)}.gz'
            rec=dict(t=t,rank=k,ver=ver,at=now(),memo=z.dump(),root=identity(t,s),stats=z.stats,loss=str(ans),wall=b[0]-old[0],cpu=b[1]-old[1],peak=b[2])
            store(dst,rec)
            if not verify:previous=rec
            else:
                assert rec['loss']==previous['loss']
                assert previous['memo'].keys()==rec['memo'].keys()
                for p,w in rec['memo'].items():
                    assert all(previous['memo'][p][q]==w[q]for q in ('t','s','a','v','offered','detail'))
    finally:m.close()
if __name__=='__main__':
    if sys.argv[1]=='build':build(sys.argv[2])
    if sys.argv[1]=='run':proof(*sys.argv[2:4],*map(int,sys.argv[4:]))
