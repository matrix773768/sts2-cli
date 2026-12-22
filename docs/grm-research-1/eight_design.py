"""New size extrapolation in 24 synthetic contexts. Separate observation and answer packets."""
from numbers_io import *
from itertools import permutations
T=D/'eight'
DOSES=(8,16,64)
LESSONS=(0,4,16,64)
@lru_cache(None)
def labels():return {canon(f):i for i,f in enumerate(forms(4))}
def variables(t):
    if isinstance(t,(int,np.integer)):return 'v'
    return (t[0],variables(t[1]),variables(t[2]))
def typeid(t):
    return labels().get(canon(variables(t)),-1)
def bind(t,order):
    source=iter(order)
    def sub(x):
        return next(source)if x=='v'else(x[0],sub(x[1]),sub(x[2]))
    return sub(t)
def eq(t):
    if isinstance(t,int):return ('v',t)
    op,left,right=t
    v,w=eq(left),eq(right)
    if op==2:return (2,v,w)
    parts=[]
    for a in (v,w):
        parts+=list(a[1:])if a[0]==op else [a]
    return (op,*sorted(parts,key=str))
@lru_cache(None)
def vocab():
    basic={}
    for expr in forms(4):
        for order in permutations(range(4)):
            x=bind(expr,order)
            basic.setdefault(eq(x),x)
    allforms=list(basic.values())
    np.random.default_rng(65019821).shuffle(allforms)
    tags=np.array([typeid(v)for v in allforms],np.int32)
    assert len(allforms)==812 and len(set(tags))==63
    return allforms,tags,np.bincount(tags)
@lru_cache(None)
def groups():
    x=[t for t in combinations(range(8),4) if t[0]==0]
    return np.array(x+[tuple(i for i in range(8)if i not in t)for t in x])
def draw():
    r=np.random.default_rng(82110513)
    pool=[i for i,v in enumerate(forms(4))if v[0]!=0]
    assert len(pool)==48
    def inputs(n):
        x=r.integers(0,8,(8,n),np.int32)
        if n==192:x[:,128:]=r.integers(0,15,(8,64),np.int32)
        seen=set()
        for j in range(n):
            while x[:,j].tobytes()in seen:x[:,j]=r.integers(0,8 if j<128 else 15,8,np.int32)
            seen.add(x[:,j].tobytes())
        return x
    train=[];test=[];boards=[];classes=[];cues=[];px=[];py=[];tx=[];ty=[]
    for world in range(24):
        known=r.choice(pool,8,replace=False).tolist()
        classes.append(known)
        outside=sorted(set(pool)-set(known))
        for i in range(64):
            k=int(r.choice(known));order=r.permutation(8)[:4].tolist()
            x=inputs(64)
            train.append((world,k,order));px.append(x);py.append(exact(forms(4)[k],order,x))
        for i in range(24):
            if i<12:l,m=r.choice(known,2,replace=False).tolist()
            elif i<18:l,m=int(r.choice(known)),int(r.choice(outside))
            else:l,m=r.choice(outside,2,replace=False).tolist()
            order=r.permutation(8).tolist()
            x=inputs(192)
            y=exact(forms(4)[l],order[:4],x)+exact(forms(4)[m],order[4:],x)
            test.append((world,l,m,order))
            tx.append(x);ty.append(y)
    order=r.permutation(576)
    return [train,[test[i]for i in order],classes],np.stack(px),np.stack(py),np.stack(tx)[order],np.stack(ty)[order]
def guard():
    assert left()>6000 and not Path('freeze.json').exists()and not Path('PAUSE').exists()
    return safety()
def check():
    d=js('eight-lock.json')
    assert all(fh(k)==v for k,v in d['code'].items())
    for name in ('supports','practice','groups'):assert d[name]==fh(T/(name+'.npz'))
    return d
def pin():
    guard()
    layout,px,py,tx,ty=draw()
    wt=js('fork-lock.json')['weights']
    inventory,tag,n=vocab()
    files='EIGHT.md eight_design.py eight_send.py numbers_io.py inverse_domain.py inverse_fit.py inverse_net.py inverse_search.py fork-lock.json'.split()
    d=dict(start=now(),code={k:fh(k)for k in files},weights=wt,steps=LESSONS,doses=DOSES,
        practice=save_np(T/'practice.npz',x=px,y=py),supports=save_np(T/'supports.npz',x=tx[:,:,:64],y=ty[:,:64]),
        groups=save_np(T/'groups.npz',context=np.array([i[0]for i in layout[1]],np.int32)),truth=save_np(T/'query.npz',x=tx[:,:,64:],y=ty[:,64:]),
        layout=put(T/'sealed.gz',layout),catalog=put(T/'catalog.gz',inventory),counts=n.tolist())
    print(put('eight-lock.json',d),Counter(n.tolist()))
if __name__=='__main__':
    with job('eight-plan'):pin()
