"""Transparent action reference. State at observation, before a play."""
from base import *
from itertools import product,permutations,combinations
from functools import cache
from math import comb,prod
BASE=(5,4,1,1,0)
LET='SDBCX'
Z=(0,)*5
def sub(x,y):return tuple(a-b for a,b in zip(x,y))
def add(x,y):return tuple(a+b for a,b in zip(x,y))
def pools(b,x=0):
    if sum(b)>=5:return Z,b,5
    return b,sub((5,4,1,b[3],x),b),5-sum(b)
@cache
def draws(b,x=0):
    given,p,k=pools(b,x)
    r=[]
    for h in product(*(range(min(k,a)+1)for a in p)):
        if sum(h)==k:r.append((add(given,h),sub(p,h),prod(map(comb,p,h))))
    w=comb(sum(p),k)
    assert w and sum(v[2]for v in r)==w
    return r,w
# types 7..10: normalized leaf S, M, twig S. 7/9 LeafM, 8/10 TwigM. 9/10 twig first.
def state(i,h,m=0):return i,tuple(h),(0,)*len(h),m,0,0,0
def roots(i):
    if i<5:
        p=range(*[(58,60),(44,49),(47,50),(40,43),(41,43)][i])
        for h in p:yield state(i,[h]),F(1,len(p))
    elif i==5:
        for h in permutations(range(22,27),2):yield state(i,h),F(1,20)
    elif i==6:
        for h,m in product(permutations(range(27,30),2),range(3)):yield state(i,h,m),F(1,18)
    else:
        for a in range(7,11):
            mid=range(33,37)if a%2 else range(27,30)
            for l,m,t,o in product(range(12,17),mid,range(8,13),range(2)):
                if t==l:continue
                h=(l,m,t) if a<9 else(t,m,l)
                yield state(a,h,o),F(1,8*len(mid)*5*(4 if h[0]==12 else 5))
def ident(g):return '.'.join(map(str,(g[0],*g[1],g[3])))
def hands(h):return ''.join(a*n for a,n in zip(LET,h))
def spikes(g,t):return 2 if g[0]==5 and (g[3]-t)%3==1 else 0
def harm(g,t,b):
    i,h,v,m,s,w,q=g
    return (8 if b else 6)*(3 if v[t]else 2)*(70 if i==3 and m else 75 if i==4 and w else 100)//200
def legal(g,hand,e):
    yield 'E'
    if e>0:
        if hand[1]:yield 'D'
        if hand[4]:yield 'X'
        for j,h in enumerate(g[1]):
            if h:
                if hand[0]:yield 'S'+str(j)
                if e>1 and hand[2]:yield 'B'+str(j)
def hit(g,e,d,a):
    i,h,v,m,s,w,q=g
    if a=='D':return g,e-1,d+(3 if i==6 and w else 5),0
    if a=='X':return g,e-1,d,0
    t=int(a[1]);bash=a[0]=='B';loss=harm(g,t,bash)
    hh=list(h);vv=list(v)
    hh[t]=max(0,h[t]-max(0,loss-q));vv[t]+=2*bash
    d-=spikes(g,t)
    if i==6 and not hh[t]and any(hh):s=-1
    return (i,tuple(hh),tuple(vv),m,s,w,max(0,q-loss)),e-1-bash,max(0,d),max(0,-d)
def finish(g,d):
    i,h,v,m,s,w,q=g
    if not any(h):return 0,0,()
    v=tuple(max(0,a-1)if b else 0 for a,b in zip(v,h))
    x=q=0;ms=[(m+1)%3]
    if i==0:
        damage=0 if m==1 else 6+s;s+=7*(m==1)
    elif i==1:
        damage=[13+s,7+s,0][m];q=6*(m==1);s+=3*(m==2)
    elif i==2:
        damage=[13+s,4*(2+s),0][m];q=8*(m==2);s+=2*(m==2)
    elif i==3:
        damage=[0,8,14][m];ms=[1 if m!=1 else 2]
    elif i==4:
        damage=[9,12,7][m]+s;w=int(m==0);s+=3*(m==2);ms=[j for j in range(3)if j!=m]
    elif i==5:
        damage=sum((0,12,8)[(m-t)%3]for t,a in enumerate(h)if a)
    elif i==6:
        w=max(0,w-1);damage=0
        if s==-1:ms=[m];s=5
        else:
            for t,a in enumerate(h):
                if a:
                    u=(m+t)%3;damage+=[6+2*s,9+s,0][u];w+=2*(u==2)
    else:
        l,a,t=h if i<9 else h[::-1];p=m%2;r=m//2
        damage=4*bool(l and not p)+5*bool(t)+(9 if i%2 else 12)*bool(a and r)
        x=int(bool(l and p))+(2 if i%2 else 1)*bool(a and not r)
        ms=[int(l>0 and p==0)+2*j for j in ([0]if not a or r==2 else [1] if r==0 else [0] if i%2 else [0,2])]
    return max(0,damage-d),x,tuple((i,h,v,j,s,w,q)for j in ms)
def remove(h,a):
    l=list(h);l[LET.index(a[0])]-=1;return tuple(l)
def routes(g,h,e=3,d=0):
    assert not h[4]  # use observation recursion for Slimed instead
    for a in legal(g,h,e):
        if a=='E':
            paid,dx,n=finish(g,d);yield ('E',),paid,dx,n
        else:
            f,k,b,p=hit(g,e,d,a)
            if not any(f[1]):yield (a,),p,0,()
            else:
                for u,z,y,n in routes(f,remove(h,a),k,b):
                    yield (a,)+u,p+z,y-(a=='X'),n
