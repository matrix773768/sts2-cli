"""Read-only copy of the frozen generator functions without lab, launch code or disk generation."""
import hashlib,json
def sha(x):return hashlib.sha256(x).hexdigest()
def raw(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()
import random
from splits import *
from lesson import truth,expert
from cpu import run
def draw(r,wide=False):
    h,p=(22,7) if wide else (9,4)
    n=r.randint(6,7) if wide else r.randint(3,5)
    rows=[[r.randint(1,h) for _ in range(12)]+[r.randint(1,p),r.randrange(2),r.randint(1,h),r.randint(0,h),r.randint(0,4),r.randint(0,12)] for _ in range(n)]
    return [r.randint(1,h),r.randint(1,6),r.randint(1,h+2),r.randrange(2),rows]
def identity(w):
    # Ignore row names/order and the irrelevant spare channel.
    return sha(raw(w[:4]+[sorted([x[:-1] for x in w[4]])]))
def grade(q,w):
    y=truth(q,w)
    code=expert(q,w[3])
    m=run(code,w)
    assert (m.status,m.answer)==(0,y) and len(code)<=WIDTH,(q,code,m,y)
    return y
def single(q,r,wide=False):
    w=draw(r,wide)
    return [q,w,grade(q,w)]
def paired(q,r):
    # Two unrelated bases, each paired with a one-coordinate counterfactual.
    rows=[];kinds=[]
    for change in (True,False):
        for attempt in range(100):
            w=draw(r)
            y=truth(q,w)
            if y==EMPTY:continue
            if q.r==5:
                candidates=[(-1,3)]
            else:
                candidates=[(i,k) for i in range(len(w[4])) for k in ([q.a]+([q.b] if q.b>=0 else [])+([q.c] if q.c>=0 else [])+([16] if q.g&1 else []))]
                r.shuffle(candidates)
                if not change and attempt>=2:candidates.append((0,17))
            for i,k in candidates:
                v=w[:4]+[[x[:] for x in w[4]]]
                if i<0:v[3]=1-v[3]
                else:
                    top=4 if k==16 else 12 if k==17 else 9
                    low=int(k<12)
                    v[4][i][k]=low+(v[4][i][k]-low+r.randint(1,top-low))%(top-low+1)
                z=truth(q,v)
                if z!=EMPTY and (y!=z)==change:
                    assert grade(q,w)==y and grade(q,v)==z
                    pair=[[q,w,y],[q,v,z]]
                    r.shuffle(pair);rows+=pair;kinds.append((i,k));break
            else:continue
            break
        else:return None
    return [rows,kinds]
def known():
    return {s:v for s,v in panel().items() if s[0]=='train'}
def trains(r):
    records=[]
    for (tag,j),v in sorted(known().items()):
        r.shuffle(v)
        for q in v:
            for sig in ([0,1] if q.r==5 else [None]):
                w=draw(r)
                if sig!=None:w[3]=sig
                records.append([j,q,w,grade(q,w),expert(q,w[3])])
    return records

def proposed(k,rol,r):
    # The new name has no trained embedding. Support exercises never ask any joint question.
    a,b=r.sample(range(12),2)
    if rol=='support':return Question(k,-1,-1,0,r.randrange(2),0,2*r.randrange(2))
    if rol=='solo':return Question(k,-1,-1,0,r.randrange(2),0,1+2*r.randrange(2))
    if rol=='other':return Question(a,k,-1,2,r.randrange(2),0,r.choice((1,3)))
    if rol=='score':return Question(k,b,-1,2,r.randrange(2),0,r.choice((1,3)))
    if rol=='cover':return Question(a,-1,k,0,2,r.randrange(2),r.randrange(4))
    if rol=='later':return Question(k,b,a,r.choice((3,4)),r.choice((2,3)),r.randrange(2),r.choice((0,3)))
    raise ValueError(rol)

def new_word(k,rol,r):
    while True:
        q=proposed(k,rol,r)
        if not any(tags(q)):return q

def make(hold,seed,n,pairs,m,adapts):
    rng=random.Random(seed)
    p=panel(hold)
    data={}
    for (tag,k),v in sorted(p.items(),key=str):
        if tag=='train':
            for u in ('familiar','wide') if k==0 else ('mid',) if k==1 else ('fresh','size'):
                data[u+'|seen']=[single(rng.choice(v),rng,u in ('wide','size')) for _ in range(4*n)]
        else:
            # Uniform within each semantic stratum, then n independent ancestors.
            data[tag+'|'+k]=[single(rng.choice(v),rng) for _ in range(n)]
    aux={}
    # Fixed number of four-answers by relation, conditional on constructing valid interventions.
    candidates=defaultdict(list)
    for (tag,k),v in sorted(p.items(),key=str):
        if tag!='train':
            for q in v:candidates[q.r].append(q)
    for k,v in sorted(candidates.items()):
        aux[str(k)]=[]
        attempts=0
        while len(aux[str(k)])<pairs:
            attempts+=1;assert attempts<100*pairs
            u=paired(rng.choice(v),rng)
            if u is not None:aux[str(k)].append(u)
    adapt={}
    for k in (range(12,18) if hold else range(18,22)):
        adapt[str(k)]={rol:[single(new_word(k,rol,rng),rng) for _ in range(adapts if rol=='support' else m)] for rol in ('support','solo','other','score','cover','later')}
    return dict(panel=data,pairs=aux,adapt=adapt)
def roots(data):
    for v in data['panel'].values():
        for q,w,y in v:yield identity(w)
    for v in data['pairs'].values():
        for rows,_ in v:
            yield from sorted({identity(w) for _,w,_ in rows}) # ignore repeats inside one intervention group
    for group in data['adapt'].values():
        for v in group.values():
            for q,w,y in v:yield identity(w)
