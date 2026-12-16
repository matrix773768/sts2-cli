"""Pre-registered selectors. A call takes one discovery fold, never an outcome fold."""
from itertools import product,permutations,combinations,count
from functools import lru_cache
import numpy as np
import hashlib
PATH=np.asarray(list(product(range(4),repeat=3)))
PAIRS=list(combinations(range(8),2))
FLAT=np.arange(512).reshape(8,4,4,4)
KINDS=('L8','R8','M2')

def lottery(seed):
    def draw(name,n):
        for i in count():
            msg=('rp11/%s/%d/%d'%(name,int(seed),i)).encode()
            x=int(hashlib.sha256(msg).hexdigest(),16)
            if x < 2**256 - (2**256)%n:return x%n
    return draw('square',576),draw('keypair',28)
def number(path):return int(16*path[0]+4*path[1]+path[2])

@lru_cache(None)
def squares():
    def extend(rows):
        if len(rows)==4:
            yield rows
            return
        for r in permutations(range(4)):
            if all(all(i!=j for i,j in zip(r,old)) for old in rows):
                yield from extend(rows+(r,))
    z=np.array(list(extend(())))
    assert z.shape==(576,4,4)
    return z

@lru_cache(None)
def gather(method):
    # Index the actual 128 allowed cells. Each action has exactly 32 entries.
    if method=='M2':idx=FLAT[np.array(PAIRS)].reshape(28,128)
    else:
        t=squares()
        k,a,b=np.indices((8,4,4)).reshape(3,-1)
        c=(t[:,a,b]+(k if method=='R8' else 0))%4
        idx=FLAT[k,a,b,c]
    assert all(len(set(row))==128 for row in idx)
    labels=PATH[idx%64]
    order=np.argsort(labels.transpose(0,2,1),axis=-1,kind='stable')
    indices=np.take_along_axis(idx[:,None,:],order,2).reshape(len(idx),3,4,32)
    for j in range(3):
        assert (PATH[indices[:,j]%64,j]==np.arange(4)[:,None]).all()
    return idx,indices

def sparse(y,method,design=None):
    assert method in KINDS and y.shape==(8,64)
    idx,g=gather(method)
    if design is not None:g=g[design:design+1]
    return y.reshape(-1)[g].sum(axis=-1)

def means(x):
    z=x.reshape(4,4,4)
    return np.stack((z.mean((1,2)),z.mean((0,2)),z.mean((0,1))))
def factors(x):
    mu=float(x.mean())
    q=means(x)-mu
    u=(q[0,:,None,None]+q[1,None,:,None]+q[2,None,None,:]).reshape(64)
    r=x-(u+mu)
    assert np.max(np.abs(q.sum(1)))<1.e-8 and np.max(np.abs(means(r)))<1.e-8
    assert abs(np.mean(u*r))<1.e-7
    return q,u+mu,r

def result(mask,coverage=None):
    assert mask.ndim==2 and mask.shape[1]==64 and mask.any(axis=1).all()
    best=mask.argmax(axis=1)
    n=mask.sum(axis=1)
    equal=(mask/n[:,None]).mean(axis=0)
    assert abs(equal.sum()-1)<1.e-9
    item=dict(index=best.tolist(),ties=n.tolist(),split=equal.tolist())
    if coverage is not None:item['outside']=(~((coverage%64)==best[:,None]).any(axis=1)).astype(int).tolist()
    return item
def by_menu(scores,coverage=None):
    z=scores.reshape(-1,3,4)
    low=z==z.min(axis=2,keepdims=True)
    ok=low[:,0,PATH[:,0]]&low[:,1,PATH[:,1]]&low[:,2,PATH[:,2]]
    return result(ok,coverage)
def by_path(y):
    return result((y==y.min()).reshape(1,64))
def model_options(scores):
    v=np.asarray(scores,dtype='float64')
    assert v.shape==(64,) and np.isfinite(v).all()
    return {'M':by_menu(means(v)),'X':by_path(v)}
def fixed(p):
    return [dict(id=v['id'],enemy=v['enemy'],arm=v['arm'],run=v['run'],choices=model_options(v['values'][20:]))
            for v in p['results'] if v['arm'] in ('V7','M999-N')]

def select(y,world):
    # Losses and the equally weighted two-enemy averages are dyadic.
    assert y.shape==(8,64) and np.isfinite(y).all()
    z={}
    for k in (1,2,4,8):
        f=y[:k].mean(axis=0)
        q,a,r=factors(f)
        label='2prefix' if k==2 else str(k)
        z['M'+label]=by_menu(q)
        z['X'+label]=by_path(f)
    assert by_path(a)==z['M8'] and by_path(a+r)==z['X8']
    for pct in (25,50,75):z['S'+str(pct)]=by_path(a+r*(pct/100))
    sq,pair=lottery(world)
    for m in KINDS:
        allidx=gather(m)[0]
        totals=sparse(y,m)
        z[m]=by_menu(totals,allidx)
        i=pair if m=='M2' else sq
        z[m+'_one']=by_menu(sparse(y,m,i),allidx[i:i+1])
        assert z[m]['index'][i]==z[m+'_one']['index'][0]
    return z

def mass(x):
    return np.bincount(x['index'],minlength=64)/len(x['index'])
def flips(y):
    # Directed contrasts. Given the second action, compare the first with skip;
    # the remaining axis is integrated uniformly, including its skip.
    for i,j in permutations(range(3),2):
        cells=y.reshape(4,4,4).transpose(i,j,3-i-j).mean(axis=2)
        gain=cells[3]-cells
        for a,b in product(range(3),repeat=2):
            yield (i,a,j,b),float(gain[a,3]),float(gain[a,b])

def test():
    import rp11_reference as ref
    ref.selftest()
    m=ref.squares()
    for method in KINDS:
        idx=gather(method)[0]
        if method=='M2':continue
        mask=np.zeros((576,512),bool)
        np.put_along_axis(mask,idx,True,1)
        assert np.array_equal(mask.reshape(m.shape),m if method=='R8' else np.repeat(m[:,:1,:],8,axis=1))
    rng=np.random.default_rng(110011)
    raw=rng.integers(-70,151,size=(8,64))
    for method in KINDS:
        idx=gather(method)[0]
        expected=sparse(raw,method)
        for i,v in enumerate(idx):
            fake=np.full(512,1234567)
            fake[v]=raw.reshape(-1)[v]
            assert np.array_equal(sparse(fake.reshape(8,64),method,i)[0],expected[i])
    for path in range(64):
        y=np.tile(np.sum(PATH!=PATH[path],1),(8,1))
        for k,v in select(y,'811').items():assert set(v['index'])=={path},k
    for w,y in [('123',raw),('556',np.zeros_like(raw)),('27',raw%2),('99',(raw+raw[::-1])/2)]:
        assert lottery(w)==ref.lottery(w)
        d=select(y,w)
        for k,ix in ref.choose(y,w).items():assert d[k]['index']==np.atleast_1d(ix).tolist()
        if not y.any():
            assert all(set(v['index'])=={0} and set(v['split'])=={1/64} for v in d.values())
    assert len(list(flips(raw.mean(0))))==54
    print('64 additive, 1180 sparse draws, 576 ordered squares, exact ties and rotation passed')
if __name__=='__main__':test()
