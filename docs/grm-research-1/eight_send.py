"""Four-leaf read-once expressions. Score no queries here."""
from eight_design import *
M=812
@lru_cache(None)
def compilation():
    pool=vocab()[0];a=[]
    for expr in pool:
        code=[]
        def sub(v):
            if type(v)==int:return v
            i,j=sub(v[1]),sub(v[2])
            code.append((v[0],i,j))
            return 3+len(code)
        assert sub(expr)==6
        a.append(code)
    return np.array(a,np.int32).transpose(1,2,0)
def table_values(x,splits,programs):
    # x is [8,n], splits slots refer to the subset, programs to templates.
    codes=compilation();z=[x[groups()[splits,codes[0,h,programs]]]for h in [1,2]]
    tmp=[]
    for i,(t,f,g)in enumerate(codes):
        if i:
            z=[]
            for ptr in (f,g):
                s=ptr[programs]
                v=x[groups()[splits,np.minimum(3,s)]]
                for j,out in enumerate(tmp):
                    p=s==(4+j)
                    v[p]=out[p]
                z.append(v)
        a,b=z
        op=t[programs,None]
        value=np.where(op==0,a+b,np.where(op==1,a*b,np.maximum(a-b,0)))
        tmp.append(value)
    return tmp[-1]
def predictions(x,ids):
    u,r=np.divmod(ids,M)
    g,l=np.divmod(u,M)
    return table_values(x,g,l)+table_values(x,g+35,r)
def index_item(x,y):
    # Linear integer projection over the first eight observations only. Every collision is checked.
    col=np.arange(70*M,dtype=np.int32)
    head=table_values(x[:,:8],col//M,col%M).reshape(2,35*M,8)
    coeff=np.array([179,2513,40381,183239,830019,9762857,25963031,39482927],np.int64)
    u,v=head
    keys=(v@coeff)*64+col[:len(v)]//M
    need=((y[:8]-u)@coeff)*64+col[:len(u)]//M
    order=keys.argsort(kind='stable')
    keys=keys[order]
    low,high=[np.searchsorted(keys,need,side=side)for side in ['left','right']]
    width=high-low
    i=np.repeat(col[:len(u)],width)
    j=order[np.repeat(low-(np.cumsum(width)-width),width)+np.arange(len(i))]
    assert np.all(i//M==j//M)
    ids=i.astype(np.int64)*M+j%M
    selected=ids[(u[i]+v[j]==y[:8]).all(1)]
    assert len(selected)and np.all(np.diff(selected)>0)
    lists=[selected]
    for top in [16,64]:
        curr=lists[-1]
        lo=top//2 if top==16 else 16
        hit=(predictions(x[:,lo:top],curr)==y[lo:top]).all(1)
        assert hit.any()
        lists.append(curr[hit])
    return [z.tolist()for z in lists],len(i)
def catalog():
    check();items=get_np(T/'supports.npz');checks={}
    for start in range(0,576,48):
        guard()
        p=T/f'join-{start}.gz'
        if not p.exists():
            tic=time.perf_counter()
            sets=[index_item(x,y)for x,y in zip(items['x'][start:start+48],items['y'][start:start+48])]
            d=time.perf_counter()-tic
            put(p,dict(sets=sets,seconds=d))
            print(now(),start,round(d,2),flush=True)
        checks[start]=fh(p)
    print(put(T/'pairs.json',checks))
def learn():
    cfg=check()
    from inverse_fit import load
    from inverse_search import peel_batch,assemble
    from numeric_search import interp
    from flat import seed_all
    d=get_np(T/'practice.npz')
    proof={}
    for w,h in cfg['weights'].items():
        guard()
        assert h==fh(D/f'inverse-fit/extend/{w}/32768.pt')
        p=T/(w+'.json')
        if not p.exists():
            s=int(w);seed_all(s)
            net=load('extend',s,32768)
            tic=time.perf_counter()
            paths,hit,_,_=peel_batch(net,d['x'][:,:,:16],d['y'][:,:16],9)
            times=time.perf_counter()-tic
            expr=[assemble(t)for t in paths]
            v=np.stack([interp(e,x)for e,x in zip(expr,d['x'])])
            ok=(v==d['y']).all(1)
            lib=np.array([typeid(e)if good else -1 for e,good in zip(expr,ok)],np.int32)
            assert np.array_equal((hit>0).any(1),(v[:,:16]==d['y'][:,:16]).all(1))
            digest=save_np(p.with_suffix('.npz'),paths=paths,fit=(hit>0).any(1),checked=ok,lib=lib)
            put(p,dict(weights=h,seconds=times,data=digest))
            print(now(),w,round(times,3),flush=True)
        proof[w]=fh(p)
    print(put(T/'learned.json',proof))
def restrictions(arr,seed,world,m):
    _,tags,sizes=vocab()
    y=arr.reshape(24,64)[:,:m]
    local=set(map(int,y[world]))-{-1}
    nextworld=set(map(int,y[(world+1)%24]))-{-1}
    rng=np.random.default_rng(seed+58501+world*991)
    sample=set()
    for price in sorted(set(sizes)):
        chosen=np.flatnonzero(sizes==price)
        n=len(local.intersection(set(chosen)))
        sample.update(rng.permutation(chosen)[:n])
    assert sum(sizes[i]for i in sample)==sum(sizes[i]for i in local)
    return {'local':local,'random':sample,'neighbor':nextworld}
def submit():
    plan=check();guard()
    costs=[];cases=[];pkt={};learned=js(T/'learned.json')
    assert set(learned)==set(plan['weights'])
    for i,h in js(T/'pairs.json').items():
        p=T/('join-'+i+'.gz')
        assert fh(p)==h and int(i)==len(cases)
        cases.extend(v[0]for v in unpack(p)['sets'])
    assert len(cases)==576
    labels=get_np(T/'groups.npz')['context']
    _,tags,price=vocab()
    job=[]
    for j,term in enumerate(cases):
        for n,ids in zip(DOSES,term):
            values=np.array(ids,np.int32)
            left=tags[(values//M)%M];right=tags[values%M]
            job.append((j,n,values,left,right))
    for seed in learned:
        note=T/(seed+'.json')
        assert learned[seed]==fh(note)and fh(note.with_suffix('.npz'))==js(note)['data']
        d=get_np(note.with_suffix('.npz'));book=d['lib']
        out={}
        for m in LESSONS:
            masks=np.zeros((24,3,63),np.int32)
            for w in range(24):
                for k,(tag,choices)in enumerate(restrictions(book,int(seed),w,m).items()):
                    masks[w,k,sorted(choices)]=1
                    slots=sum(int(price[i]) for i in choices)
                    costs.append(dict(seed=seed,context=w,practice=m,scheme=tag,size=len(choices),programs=' '.join(map(str,sorted(choices))),binds=slots,pairs=35*slots**2,successful=int(d['checked'].reshape(24,64)[w,:m].sum()),issued=64*m))
            votes=[]
            for j,n,ids,l,r in job:
                flags=masks[int(labels[j])]
                screen=flags[:,l]+flags[:,r]
                p=screen.argmax(1)
                best=ids[p]
                votes.append([*np.where(screen.max(1)==2,best,-1),*best,ids[0]])
            out['m'+str(m)]=np.asarray(votes,np.int32).reshape(576,len(DOSES),7)
        pkt[seed]=save_np(T/f'picks-{seed}.npz',**out)
    print(put(T/'sent.json',dict(sets=fh(T/'pairs.json'),solvers=fh(T/'learned.json'),frozen=fh('eight-lock.json'),choices=pkt,ledger=table('eight-library',costs))))
def pilot():
    r=np.random.default_rng(82213);tim=time.perf_counter()
    for i in range(8):
        x=r.integers(0,8,(8,64),np.int32)
        y=exact(forms(4)[i+18],[0,2,4,6],x)+exact(forms(4)[i+44],[1,3,5,7],x)
        v,_=index_item(x,y)
        for n,p in zip(DOSES,v):assert (predictions(x,np.array(p))[:,:n]==y[:n]).all()
    print('fixture only',time.perf_counter()-tim)
if __name__=='__main__':
    k=sys.argv[1]
    with job('eight-'+k):{'pilot':pilot,'catalog':catalog,'learn':learn,'submit':submit}[k]()
