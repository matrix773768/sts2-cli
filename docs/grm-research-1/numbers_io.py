"""Auxiliary development space. Self-generated rules, with exact inputs and numeric outputs."""
from lab import *
from itertools import combinations
from functools import lru_cache
SIZE=8
PAIRS=list(combinations(range(SIZE),2))
ACTIONS=[(a,b,t) for a,b in PAIRS for t in range(4)]
ix=np.array(ACTIONS,dtype=np.int64)
INDEX=np.full((SIZE,SIZE,3),-1)
for j,(a,b,t)in enumerate(ACTIONS):
    if t<3:INDEX[a,b,t]=j
    if t!=2:INDEX[b,a,min(t,2)]=j
# Shape signatures ignore variable names and changing order or parentheses of + and *.
def canon(expr):
    if expr=='v':return 'v'
    t,a,b=expr
    a=canon(a);b=canon(b)
    if t==2:return ('Z',a,b)
    tag='+' if t==0 else '*'
    kids=[]
    for item in (a,b):
        kids+=list(item[1:]) if item[0]==tag else [item]
    return (tag,*sorted(kids,key=str))
@lru_cache(None)
def forms(k):
    if k==1:return ('v',)
    z={}
    for i in range(1,k):
        for a in forms(i):
            for b in forms(k-i):
                for t in range(3):
                    exp=(t,a,b)
                    z.setdefault(canon(exp),exp)
    return tuple(z[k] for k in sorted(z,key=str))
def allocation(f,k):
    if k>=5:return 'deep'
    if k==2:return 'source'
    # partition at semantic structure level
    h=int(sha(raw(canon(f)))[:8],16)%5
    return 'transfer' if h==0 else 'source'
def left_to_right(expr,first=0):
    if expr=='v':return [],first+1
    t,a,b=expr
    u,mid=left_to_right(a,first)
    v,last=left_to_right(b,mid)
    return u+v+[(first,mid,t)],last
def apply(code,x,y):
    return x+y if code==0 else x*y if code==1 else np.maximum(x-y,0) if code==2 else np.maximum(y-x,0)
def exact(expr,indices,x):
    it=iter(indices)
    def walk(t):
        if t=='v':return x[next(it)]
        k,a,b=t
        return apply(k,walk(a),walk(b))
    return walk(expr)
def independent(p,pos,x):
    # scalar proof in a second implementation
    it=iter(pos)
    def visit(t):
        if t=='v':return int(x[next(it)])
        a=visit(t[1]);b=visit(t[2])
        if t[0]==1:return a*b
        if t[0]==2:return max(a-b,0)
        return a+b
    return visit(p)
def choose(k,kind):
    return [(i,f) for i,f in enumerate(forms(k))if allocation(f,k)==kind]
def training_bank():
    return [np.array([left_to_right(f)[0]for _,f in choose(k,'source')],np.int64) for k in range(2,5)]
def draw_states(r,bank,b,n,top=4):
    # Random current reduction depth. Previous operations are exact training roll-in only.
    sizes=r.integers(2,top+1,b)
    schedule=np.zeros((b,3,3),np.int64)
    for k in range(2,top+1):
        z=bank[k-2]
        mask=sizes==k
        schedule[mask,:k-1,:]=z[r.integers(0,len(z),sum(mask))]
    order=r.random((b,SIZE)).argsort(1)
    step=(r.random(b)*(sizes-1)).astype(np.int64)
    x=r.integers(0,8,(b,SIZE,n),dtype=np.int32)
    v=x.copy()
    active=np.ones((b,SIZE),np.bool_)
    y=np.empty((b,n),np.int32);act=np.full(b,-1,np.int64)
    batch=np.arange(b)
    for j in range(top-1):
        l,h,t=schedule[:,j,:].T
        a=order[batch,l];c=order[batch,h]
        i=batch[step==j]
        act[i]=INDEX[a[i],c[i],t[i]]
        p=v[batch,a];q=v[batch,c]
        z=np.where(t[:,None]==0,p+q,np.where(t[:,None]==1,p*q,np.maximum(p-q,0)))
        v[batch,a]=z
        i=batch[step>j]
        x[i,a[i]]=z[i];active[i,c[i]]=False
        i=batch[sizes-2==j];y[i]=z[i]
    assert act.min()>=0
    return x,y,active,act
def evaluation(seed,per=16,nstruct=20,levels=(3,4,5,6),n=64,queries=64,wide=False):
    """Independent development probes per structure, never provided to draw_states."""
    rng=np.random.default_rng(seed)
    x=[];y=[];cases=[];truths=[]
    for k in levels:
        for kind in (('source','transfer')if k<=4 else ('deep',)):
            candidates=choose(k,kind)
            ids=rng.choice(len(candidates),min(nstruct,len(candidates)),replace=False)
            for i in ids:
                p,f=candidates[i]
                for rep in range(per):
                    pos=rng.permutation(SIZE)[:k].tolist()
                    a=rng.integers(0,8,(SIZE,n+queries),dtype=np.int32)
                    if wide:a[:,n:]=rng.integers(0,15,(SIZE,queries),dtype=np.int32)
                    v=exact(f,pos,a)
                    assert independent(f,pos,a[:,0])==v[0] and independent(f,pos,a[:,-1])==v[-1]
                    cases.append((k,kind,p,rep))
                    truths.append(pos)
                    x.append(a);y.append(v)
    return cases,truths,np.stack(x),np.stack(y)
def test():
    print('families',[(k,len(forms(k)),Counter(allocation(f,k)for f in forms(k)))for k in range(2,7)])
    assert np.all(INDEX[np.triu_indices(SIZE,1)]>=0)
    r=np.random.default_rng(3452)
    bank=training_bank()
    x,y,act,t=draw_states(r,bank,1024,16)
    for i,j in enumerate(t):
        a,b,o=ACTIONS[j]
        assert act[i,a] and act[i,b]
        if sum(act[i])==6:
            assert np.array_equal(y[i],apply(o,x[i,a],x[i,b]))
    cases,pos,x,y=evaluation(259,4)
    print(len(cases),x.shape,y.max())
if __name__=='__main__':test()
