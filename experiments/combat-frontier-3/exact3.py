"""Independent multiset/physical-index reference for the small pin-and-draw domain.
No import of the actor, forecast model or its transition generator.
"""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from math import comb
from pathlib import Path
import csv,subprocess,sys,time,json,gzip
from functools import cache
def tokens(w):
    return ''.join(str(i+1)*int(d,16) for i,d in enumerate(reversed(hex(int(w))[2:])))
def order(s):return ''.join(sorted(s))
def remove(s,minus):
    for k in minus:
        assert k in s
        s=s.replace(k,'',1)
    return s
def combinations_of(s,n):
    yield from Counter(map(''.join,combinations(s,n))).items()
def incoming(z):
    amount=6
    for k in range(z):
        if k%3==1:amount+=7
    return 0 if z%3==1 else amount
def actlist(deck,s):
    z,hp,h,b,t,e,g=s
    actions=[0]
    if not e:return actions
    dump=remove(deck,h+b)
    for k in set(h):
        if k=='3' and hp>9 and dump:actions.extend(30+int(x) for x in set(dump))
        else:actions.append(int(k))
    return sorted(actions)
class Table:
    def __init__(self,deck,end):
        self.deck=deck
        self.end=end
        self.belief=cache(self.belief)
        self.transition=cache(self.transition)
        self.bound=cache(self.bound)
    def belief(self,b,t):
        held=t
        remain=remove(b,t)
        if len(b)<5:
            held=b
            remain=remove(self.deck,b)
        n=5-len(held)
        den=comb(len(remain),n)
        out=[(order(held+u),remove(remain,u),w)for u,w in combinations_of(remain,n)]
        assert sum(w for h,b,w in out)==den
        return out,den
    def transition(self,h,b,t,e,g,act):
        if act==0:
            pairs,n=self.belief(b,t)
            return [(a,r,'',3,0,m)for a,r,m in pairs],n
        name=str(act)[0]
        rem=remove(h,name)
        disc=remove(self.deck,h+b)
        if act>=30:
            t=str(act%10);assert t in disc
            b=order(t+b)
        if name=='2':g+=5
        if name=='5':g+=8
        if name in '45':
            avail=b or disc
            choices=t or avail
            if choices:
                return [(order(rem+x),remove(avail,x),'',e-1,g,w)for x,w in Counter(choices).items()],len(choices)
        return [(rem,b,t,e-1,g,1)],1
    def edges(self,s,a):
        z,hp,h,b,t,e,g=s
        loss=max(0,incoming(z)-g)if a==0 else 0
        hp-=6 if a==1 else 9 if a in (3,4)or a>30 else 0
        if hp<=0:return 0,[],1
        kids,n=self.transition(h,b,t,e,g,a)
        return loss,[((z+int(a==0),hp,*x),w)for *x,w in kids],n
    def bound(self,s):
        if s[0]>=self.end:return 0,None
        lo=hi=None
        for a in sorted(actlist(self.deck,s),key=lambda v:v==0):
            l,u=self.action(s,a)
            if lo is None or l<lo:lo=l
            if u is not None and (hi is None or u<hi):hi=u
            if hi==0:break
        return lo,hi
    def action(self,s,a):
        fee,out,n=self.edges(s,a)
        if not out:return fee,fee
        if n==1:
            l,u=self.bound(out[0][0])
            return l+fee,None if u is None else u+fee
        lo=hi=0
        for x,w in out:
            l,u=self.bound(x);lo+=w*l
            if u is None:hi=None
            elif hi is not None:hi+=w*u
        return fee+F(lo,n),None if hi is None else fee+F(hi,n)
    def roots(self,hp,z):
        data,n=self.belief(self.deck,'')
        return {(z,hp,h,b,'',3,0):F(w,n)for h,b,w in data}
    def score(self,raw,hp,z):
        openers=self.roots(hp,z);front=openers.copy();opt=0
        for s,w in openers.items():
            l,u=self.bound(s)
            if l!=u:raise ArithmeticError((s,l,u))
            opt+=w*l
        mistakes=F(0);paid=F(0);terminal=F(0);values=[];counts=Counter()
        for r in csv.reader(raw.decode().splitlines()):
            if r[0]=='done':
                assert abs(float(r[1])-float(paid))<1e-8 and not front and terminal==1
                break
            turn,life,h,b,t,e,g=map(int,r[1:8])
            s=(turn,life,tokens(h),tokens(b),str(t)if t else '',e,g)
            mass=front.pop(s);assert abs(float(mass)-float(r[8]))<1e-10
            action=int(r[9]);est={int(x.split(':')[0]):float(x.split(':')[1])for x in r[12].split()}
            assert sorted(est)==actlist(self.deck,s)and est[action]-min(est.values())<1.e-8
            base,ub=self.bound(s)
            q,u=self.action(s,action)
            if q!=u or base!=ub:raise ArithmeticError((s,action,q,u,base,ub))
            loss=q-base;mistakes+=loss*mass
            fee,out,den=self.edges(s,action);assert fee==int(r[10])
            paid+=mass*fee
            if not out:terminal+=mass
            for child,k in out:front[child]=front.get(child,0)+mass*k/den
            counts[action]+=mass
            truth={}
            for a in est:
                x,y=self.action(s,a);truth[a]=(str(x),str(y))
            values.append([s,str(mass),action,float(loss),truth,est])
        assert terminal==1 and paid==opt+mistakes
        return dict(opt=str(opt),paid=str(paid),R=str(mistakes),end=str(terminal),states=len(values),
          visits={k:float(v)for k,v in counts.items()},values=values)
def case(exe,deck,hp,z,mode,depth):
    opts=dict(U=(0,0),F=(1,0),B=(1,1),D=(2,0))
    start=time.monotonic()
    raw=subprocess.check_output([exe,str(deck),str(hp),str(z),*map(str,opts[mode])])
    wall=time.monotonic()-start
    oracle=Table(tokens(deck),z+depth)
    t=time.monotonic()
    a=oracle.score(raw,hp,z)
    return dict(**a,wall=wall,verify=time.monotonic()-t,count=oracle.bound.cache_info().currsize)
if __name__=='__main__':
    x=case(Path(__file__).resolve().parents[3]/'combat-frontier-3/pin/lab.exe',0x11124,39,2,'F',6)
    print({k:v for k,v in x.items()if k!='values'})
