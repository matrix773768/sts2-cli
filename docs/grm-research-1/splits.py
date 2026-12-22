"""Structural cells are public. No retained worlds, item lists, or answers."""
from api import *
from itertools import product
from collections import defaultdict
AF=(2,3,0,1,1,3,0,2,1,3,0,2)
# Each pair is removed in every context. Both operands count, including branch alternatives.
RF={1:(1,3),2:(0,2),3:(3,1),4:(1,-1),5:(2,3)}
RG={0:(3,-1),1:(-1,3),2:(2,-1),3:(-1,2),4:(3,-1),5:(1,-1)}
# Extra holes at d=1 use an otherwise available guard for each relation.
DG={0:(1,-1),1:(0,1),2:(-1,0),3:(1,-1),4:(0,1),5:(3,2)}
# Keep some pack combinations with c otherwise all such cells would disappear.
def tags(q):
    a,b,c,r,g,d,f=q
    seal=[];dev=[]
    for k in (a,b):
        if k>=0 and k<12 and f==AF[k]:
            (seal if k<8 else dev).append('attr%d'%k)
    for table,z,p in ((RF,f,'reduce'),(RG,g,'guard'),(DG if d else {},g,'pack')):
        if r in table:
            x,y=table[r]
            if z==x:seal.append(p+str(r))
            if z==y:dev.append(p+str(r))
    if c>=0 and d:
        if c<3:seal.append('cover%d'%c)
        if c in (3,4):dev.append('cover%d'%c)
    if b>=0:
        i,j=sorted((a,b))
        if i<6 and j==i+6:seal.append('bind%d'%i)
        elif i<6 and j==i+5:dev.append('bind%d'%i)
    return tuple(sorted(seal)),tuple(sorted(dev))

def phase(q):
    if q.d or q.r==5:return 2
    return int(q.r>=3 or q.g>=2)

def space():
    for r,g,d,f in product(range(6),range(4),range(2),range(4)):
        if r==4 and f==2:continue # sum(net) would be the same question
        for a in range(12):
            for b in range(12) if r else (-1,):
                if a==b or (r==1 and a>b):continue
                for c in range(12) if g&2 else (-1,):
                    if c>=0 and c in (a,b):continue
                    yield Question(a,b,c,r,g,d,f)

def key(q):
    # Constant-free identity. Single spelling per semantic operator. Joint addition commutes.
    a,b,c,r,g,d,f=q
    if r==1:a,b=sorted((a,b))
    if r==4 and f==2:r=2
    return (a,b,c,r,g,d,f)

def panel(hold=False):
    pool=defaultdict(list)
    for q in space():
        h,v=tags(q)
        if h and v:continue
        if not h and not v:
            pool[('train',phase(q))].append(q)
        elif (h if hold else v):
            t=h if hold else v
            if len(t)>2:continue
            bucket='early' if phase(q)==0 else 'late'
            if len(t)==1:pool[(bucket,t[0])].append(q)
            else:pool[(bucket,'two-'+'.'.join(sorted(''.join(j for j in s if not j.isdigit()) for s in t)))].append(q)
    return dict(pool)
