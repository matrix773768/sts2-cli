"""Primitive rules and a separate physical draw enumerator."""
from dp import *
def plus(x,y):return tuple(k+l for k,l in zip(x,y))
def active(a,spent):
    n=list(deck(a));n[3]=0
    if spent:n[4]=0
    return tuple(n)
def without(pool,h):
    return sub(pool,h[:3]+(0,h[4]))
@cache
def draws(a,f,b):
    n=sum(b)
    if n>=5:p=b;prefix=Z
    else:prefix=b;p=without(active(a,f),b)
    physical=[j for j,x in enumerate(p)for _ in range(x)]
    assert min(p)>=0
    c=Counter()
    for indices in combinations(range(len(physical)),5-sum(prefix)):
        h=list(prefix);r=list(p)
        for j in indices:
            h[physical[j]]+=1;r[physical[j]]-=1
        c[tuple(h),tuple(r)]+=1
    den=math.comb(len(physical),5-sum(prefix));assert sum(c.values())==den and den>0
    return [(k,r,w)for(k,r),w in c.items()],den
def extra(a,h,b):
    assert a in (9,10)and h[4]==b[4]==0
    p=b if sum(b)else without(active(a,True),h)
    assert min(p)>=0 and sum(p)>0
    return [(change(h,k,1),change(p,k,-1),w)for k,w in enumerate(p)if w],sum(p)
# cost, damage, guard, Vulnerable
POWER={1:(1,9,0,0),2:(1,0,8,0),3:(2,10,0,3),7:(3,32,0,0),8:(1,5,5,0),9:(1,9,0,0),10:(1,0,8,0),11:(1,0,0,0),12:(2,0,30,0)}
def card(a,j):
    if j==4:return POWER[a]
    return ((1,6,0,0),(1,0,5,0),(2,8,0,2))[j]
def encode(a,g,slots,e):
    out=[]
    for idx,j in enumerate(slots):
        if j==3:continue
        en,hit,_,_=card(a,j)
        if e<en:continue
        if hit:
            out.extend((LET[j]+str(k),idx)for k,v in enumerate(g[1:3])if v)
        else:out.append((LET[j],idx))
    return out+[('E',None)]
def legal(a,g,h,e):
    return [k for k,_ in encode(a,g,[j for j,v in enumerate(h)if v],e)]
def dead(g):return g[1]==g[2]==0
def thorn(g,j):return g[0]==5 and (g[5]-j)%3==1
def step(a,g,h,e,d,k):
    j=LET.index(k[0]);h=change(h,j,-1)
    cost,damage,guard,vul=card(a,j)
    e-=cost;assert e>=0
    v=list(g);i=g[0];loss=0
    d+=guard*3//4 if i==6 and g[7]else guard
    if damage:
        t=int(k[1]);assert g[1+t]>0
        damage+=2*(a==11 and g[10])
        mul=70 if i==3 and g[5]else 75 if i==4 and g[7]else 100
        hit=damage*mul*(3 if g[3+t]else 2)//200
        v[3+t]+=vul;v[8+t]=max(0,g[8+t]-hit)
        v[1+t]=max(0,g[1+t]-max(0,hit-g[8+t]))
        if thorn(g,t):loss=max(0,2-d);d=max(0,d-2)
    if j==4 and a>=11:v[10]=1
    return tuple(v),h,e,d,loss
def attack(g,j):
    i,x,y,v,l,m,s,w,q,r,f=g
    if i==0:return (0,1)if m==1 else(6+s,1)
    if i==1:return [13+s,7+s,0][m],1
    if i==2:return [(13+s,1),(2+s,4),(0,1)][m]
    if i==3:return [0,8,14][m],1
    if i==4:return [9,12,7][m]+s,1
    if i==5:return [(0,1),(4,3),(8,1)][(m-j)%3]
    if i==6:
        if x*y==0 and not s:return 0,1
        return [(3+s,2),(9+s,1),(0,1)][(m+j)%3]
    return [13+s+3*(m==1 and j==1),7+s,0][(m+1+j)%3],1
def end(g,d):
    i,x,y,v,l,m,s,w,q,r,f=g
    loss=max(0,sum(math.prod(attack(g,j))for j,hp in enumerate((x,y))if hp)-d)
    v=max(0,v-1)if x else 0;l=max(0,l-1)if y else 0
    ms=[(m+1)%3];q=r=0
    if i==0:s+=7*(m==1)
    elif i==1:s+=3*(m==2);q=6*(m==1)
    elif i==2:s+=2*(m==2);q=8*(m==2)
    elif i==3:ms=[2 if m==1 else 1]
    elif i==4:s+=3*(m==2);w=int(m==0);ms=[k for k in range(3)if k!=m]
    elif i==6:
        w=max(0,w-1)
        if not x*y and not s:ms=[m];s=5
        else:w+=2*sum(hp>0 and (m+j)%3==2 for j,hp in enumerate((x,y)))
    elif i==7:
        if m==1:s+=3
        if m==0 and x:q=6
        if m==2 and y:r=6
    return loss,tuple((i,x,y,v,l,k,s,w,q,r,f)for k in ms)
def boundary(a,g,h,b,e,d,seq):
    cost=0
    for j,k in enumerate(seq):
        assert k in legal(a,g,h,e)
        if k=='E':
            z,ns=end(g,d);cost+=z
            return cost,[(1,v,b,None,3,0,1)for v in ns],len(ns),j+1
        g,h,e,d,z=step(a,g,h,e,d,k);cost+=z
        if dead(g):return cost,[],1,j+1
        if k[0]=='A'and a in (9,10):
            opts,n=extra(a,h,b)
            return cost,[(0,g,r,h1,e,d,w)for h1,r,w in opts],n,j+1
    raise AssertionError(('incomplete segment',a,g,seq))
def segments(a,g,h,e=3,d=0):
    for k in legal(a,g,h,e):
        if k=='E':yield (k,);continue
        y,r,l,m,p=step(a,g,h,e,d,k)
        if dead(y)or k[0]=='A'and a in (9,10):yield (k,)
        else:
            for path in segments(a,y,r,l,m):yield (k,)+path
