"""Synthetic domain semantics and supervised programs, exclusively for data creation.
Reference numbers are calculated without a program or VM. learner inputs live in api.py."""
from api import *
from itertools import combinations

def value(k,x,s):
    h,p,z,l=x[12:16]
    if k==0:return x[0]*h
    if k==1:return x[1]*p
    if k==2:return (x[2]+s)*h
    if k==3:return x[3]*h+z*p
    if k==4:return x[4]*p*h
    if k==5:return max(0,x[5]*h-l)
    if k==6:return (x[6]+z)*p
    if k==7:return x[7]+s*p
    if k==8:return x[8]+h*z
    if k==9:return max(0,x[9]-l)*h
    if k==10:return x[10]+l*p
    if k==11:return x[11]*h+s
    if k==12:return (x[8]+s*p)*h
    if k==13:return max(0,x[1]*h-l)+z
    if k==14:return (x[3]+l)*p+s
    if k==15:return x[11]*p+z*h
    if k==16:return (x[4]+z*p)*h
    if k==17:return max(0,x[6]+s-l)*h
    if k==18:return x[10]*h+z*p
    if k==19:return (x[0]+z)*h+s
    if k==20:return max(0,x[2]*h-l)+s*p
    if k==21:return x[7]+z*p*h
    raise ValueError(k)

def truth(q,w):
    s,e,t,alarm,rows=w
    take=range(1,len(rows)+1) if q.d else [1]
    a,b,c=[[value(k,x,s) for x in rows] if k>=0 else [0]*len(rows) for k in q[:3]]
    z=[]
    for u,v in zip(a,b):
        z.append((u,u+v,u-v,max(0,u-v),u,u if alarm else v)[q.r])
    scores=[]
    for n in take:
        for group in combinations(range(len(rows)),n):
            if (q.g&1) and sum(rows[j][16] for j in group)>e:continue
            if (q.g&2) and sum(c[j] for j in group)<t:continue
            scores.append((sum(z[j] for j in group),sum(b[j] for j in group)))
    if not scores:return EMPTY
    def reduce(k):
        vals=[pair[k] for pair in scores]
        return (max(vals),min(vals),sum(vals),max(vals)-min(vals))[q.f]
    return reduce(0)-(reduce(1) if q.r==4 else 0)

# Each training example is a single flat instruction demonstration without boundaries.
EXPR=(
'u0 hits *','u1 on *','u2 strength + hits *','u3 hits * extra on * +',
'u4 on * hits *','u5 hits * armor - Z','u6 extra + on *','u7 strength on * +',
'u8 hits extra * +','u9 armor - Z hits *','u10 armor on * +','u11 hits * strength +',
'u8 strength on * + hits *','u1 hits * armor - Z extra +','u3 armor + on * strength +',
'u11 on * extra hits * +','u4 extra on * + hits *','u6 strength + armor - Z hits *',
'u10 hits * extra on * +','u0 extra + hits * strength +','u2 hits * armor - Z strength on * +','u7 extra on * hits * +')
def expert(q,signal):
    a,b,c,r,g,d,f=q
    exp=lambda i:EXPR[i].split() if i>=0 else []
    lift=['SET'] if d else []
    mask=[]
    if g&1:mask+=['cost']+lift+['energy','le']
    if g&2:mask+=exp(c)+lift+['target','ge']
    if g==3:mask+=['*']
    def block(v):
        return v+lift+(mask+['KEEP'] if g else [])+(['MAX'],['MIN'],['SUM'],['COPY','MAX','TURN','MIN','-'])[f]
    y=exp(a)
    if r in (1,2,3):
        y+=exp(b)+{1:['+'],2:['-'],3:['-','Z']}[r]
    if r==5:y=['LOOK']+exp(a if signal else b)
    out=block(y)
    if r==4:out+=block(exp(b))+['-']
    out+=['STOP']
    return tuple(CODE[i] for i in out)
