"""Freeze chain-local indexing once. Global DATA1 ids are the only sampling labels."""
from session import *
from dataset import Dataset
from ct1_returns import prepare,plan,compute
from targets import returns,tests
from collections import Counter

def run():
    guard(5000000000)
    start=time.perf_counter()
    tests();v=Dataset(verify=True);f=v.fights;p=v.points
    assert read(PREV/'results/verified.json')['catalog']==pin(RELEASE)
    roles=obj(REG)['roles']
    assert not set(f['seed'])&set(sum(roles.values(),[]))
    chosen=[];records=[];groups=[]
    for sp in ('train','dev'):
        seeds=set();blocks=[]
        for g in TIERS:
            keys,ptr,count,ids=v.pool(2,g,'P0',sp,True,('fresh',))
            assert np.array_equal(ids,v.pool(2,g,'P0',sp,False,('fresh',))[-1])
            assert all(v.label('room',t)==g for t in np.unique(f['room'][ids]))
            lengths=Counter(map(int,f['n'][ids]))
            row=dict(split=sp,room=g,families=len(keys),battles=len(ids),C=int(f['n'][ids].sum()),lengths=lengths)
            records.append(row);blocks.extend(ids);seeds.update(keys)
        blocks=np.sort(blocks)
        ids=np.concatenate([v.chain(i) for i in blocks])
        expected=(38113,63096,246377) if sp=='train' else (4264,7139,28024)
        assert (len(seeds),len(blocks),len(ids))==expected
        assert not any(seeds.intersection(other) for other in groups)
        groups.append(seeds);chosen.append(ids)
        print(sp,expected,round(time.perf_counter()-start,2),flush=True)
    assert [(a['battles'],a['families'],a['C']) for a in records[:2]]==[(38468,29547,125836),(24628,24628,120541)]
    train,dev=chosen
    ids=np.r_[train,dev].astype(np.int32);local=np.full(len(p),-1,dtype=np.int32)
    local[ids]=np.arange(len(ids));assert np.all(local[ids]==np.arange(len(ids)))
    t=p[ids];n=len(train);next_id=t['next'][:n]
    nxt=np.where(next_id<0,-1,local[next_id])
    assert (nxt!=-1).sum()==183281 and np.all(nxt<n)
    h,y,bat=[t[k][:n] for k in ('h','y','battle')]
    pool=prepare(h,y,nxt,bat)
    assert np.all(t['y']==f[t['battle']]['y']) and np.all(f[t['battle']]['win']==(t['y']>0))
    assert np.all(np.diff(t['step'])[t['next'][:-1]>=0]>0)
    # Prove λ on the actual complete pool, including identical Y in consecutive battles.
    w=np.random.default_rng(26121800).normal(20,17,n);out=[]
    assert (y>h).any() and (y==0).any() and np.any((nxt[:-1]==-1)&(y[:-1]==y[1:]))
    for lam in [0.,.7,1.]:
        truth=returns(h,y,nxt,w,lam)
        if lam==1:assert np.array_equal(truth,h-y)
        for r in (None,np.random.default_rng(991).integers(n,size=40960)):
            job=plan(pool,r);err=np.max(abs(compute(pool,job,w[job.predict],lam)-truth[job.rows]))
            assert err<=1e-10;out.append(err)
    # Keep row numbering unmodified, allocate padding only for the two selected pools.
    length=t['len'];stride=int(length.max())
    dense=np.zeros((len(ids),stride),dtype=np.int32)
    for i in range(0,len(ids),8192):
        a=t[i:i+8192];ix=np.arange(stride)
        dense[i:i+len(a)]=v.indices[np.where(ix<a['len'][:,None],a['ptr'][:,None]+ix,0)]
        dense[i:i+len(a)][ix>=a['len'][:,None]]=0
    assert np.array_equal(np.count_nonzero(dense,axis=1),length)
    assert dense.min()==0 and dense.max()<len(v.table) and np.all(v.table[0]==0)
    print('shape',dense.shape,len(v.table),np.percentile(length,[0,50,95,99,100]),flush=True)
    ref=put_np(R/'maps.npz',ids=ids,local=local,table=dense,next_id=nxt,h=h,y=y,battle=bat)
    stats=dict(source=pin(RELEASE),map=ref,records=records,n=n,tests=out,negative=int((y>h).sum()),roles=pin(REG),
        version=sha(PREV/'dataset.py'),seconds=time.perf_counter()-start,shape=list(dense.shape))
    print(put(R/'inputs.json',stats),stats['seconds'],flush=True)
    emit('inputs.json',stats)
if __name__=='__main__':run()
