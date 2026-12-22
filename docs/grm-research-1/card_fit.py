"""Post-hoc development comparison. Finite arithmetic language, optionally with an inferred zero gate."""
from cards import *
from functools import lru_cache
@lru_cache(None)
def all_terms(variables,max_leaves):
    # Build read-once sums and products, quotient by permutation and associativity.
    levels={1:{i:(1<<i) for i in range(variables)}}
    for n in range(2,max_leaves+1):
        level={}
        for m in range(1,n//2+1):
            for u,um in levels[m].items():
                for v,vm in levels[n-m].items():
                    if um&vm:continue
                    for op in (0,1):
                        a=u[1:] if type(u)==tuple and u[0]==op else (u,)
                        b=v[1:] if type(v)==tuple and v[0]==op else (v,)
                        level[(op,*sorted(a+b,key=repr))]=um|vm
        levels[n]=level
    return [(n,w)for n,v in levels.items()for w in sorted(v,key=repr)]
def term(t,x):
    if type(t)==int:return x[t]
    a=term(t[1],x)
    for b in t[2:]:a=a+term(b,x) if not t[0] else a*term(b,x)
    return a
@lru_cache(None)
def layer_plan(variables,max_leaves):
    terms=all_terms(variables,max_leaves)
    idx={w:i for i,(_,w)in enumerate(terms)}
    plans=[]
    for size in range(2,max_leaves+1):
        for op in (0,1):
            data=[]
            for i,(n,w) in enumerate(terms):
                if size==n and op==w[0]:
                    left=w[1];right=w[2] if len(w)==3 else (op,*w[2:])
                    data.append((i,idx[left],idx[right]))
            plans.append((op,np.array(data).T))
    return np.array([n for n,t in terms]),plans
def values(x,size):
    n,plans=layer_plan(8,size)
    a=np.empty((len(n),x.shape[1]),np.int32)
    a[:8]=x[:8]
    for op,(i,j,k) in plans:
        for start in range(0,len(i),4096):
            p=slice(start,start+4096)
            a[i[p]]=a[j[p]]*a[k[p]] if op else a[j[p]]+a[k[p]]
    return a,n
def choose_rule(x,y,endpoint):
    # Priority: minimum observed single errors, then minimum syntax, then stable order.
    assert x.shape[0]==10 and x.shape[1]==len(y)
    rawvals,cost=values(x,5)
    cand=rawvals
    if endpoint==0:
        cand=np.minimum(np.maximum(rawvals-x[8],0),x[9])
    diff=cand!=y
    err=diff.sum(1)
    rank=err*100+cost
    idx=rank.argmin()
    out=[(int(idx),-1,int(err[idx]),len(rank))]
    if endpoint==1:
        # A zero gate cannot repair incorrectly predicted positive outcomes.
        floor=diff[:,y!=0].sum(1)
        gl,gw=values(x,2)
        mask=gl>=(x[8]+x[9])
        idxs=np.flatnonzero(floor*100+cost+2<rank[idx])
        if len(idxs):
            # Removing predicted positives on a zero label helps by one.
            # Removing correct positives hurts by one. All other pairs are unchanged.
            delta=np.where(y==0,-(cand[idxs]!=0).astype(np.int32),(cand[idxs]==y).astype(np.int32))
            new=err[idxs,None]+delta@mask.astype(np.int32).T
            keys=100*new+cost[idxs,None]+gw+1
            i,j=np.unravel_index(keys.argmin(),keys.shape)
            if keys[i,j]<rank[idx]:out.append((int(idxs[i]),int(j),int(new[i,j]),len(rank)+keys.size))
        if len(out)==1:out.append((*out[0][:3],len(rank)+len(idxs)*len(gw)))
    return out
def replay_card(x,ep,i,j):
    v=np.moveaxis(x,-1,0)
    raw0=term(all_terms(8,5)[i][1],v)
    if ep==0:return np.minimum(v[9],np.maximum(0,raw0-v[8]))
    if j==-1:return raw0
    return np.where(term(all_terms(8,2)[j][1],v)>=v[8]+v[9],0,raw0)
def fit(seed,n,keys,idx,x,y):
    results=[];hit=[]
    for a,(ep,k) in enumerate(keys):
        ids,ix0=idx[a,:n].T
        local=x[ids,ix0].reshape(2*n,10).T
        choices=choose_rule(local,y[ids,ix0,:,ep].flatten(),ep)
        for m,(i,j,bad,spent)in enumerate(choices):
            t=replay_card(x,ep,i,j)
            assert np.sum(t[ids,ix0]!=y[ids,ix0,:,ep])==bad
            for g in candidates(ep,k,False)+[g for g in range(32,40)if g%4==k]:
                actual=y[g,128:,:,ep]
                v=t[g,128:]
                u=v==actual;both=u.all(1)
                changed=actual[:,0]!=actual[:,1]
                results.append(dict(method=('enum','gate')[m],width=0,shots=n,seed=seed,endpoint=ep,fold=k,group=g,extra=int(g>=32),fit=int(bad==0),train_errors=bad,spent=spent,term=i,gate=j,expr=repr((all_terms(8,5)[i][1],all_terms(8,2)[j][1] if j>=0 else None)),both=int(sum(both)),total=len(both),changed=int(changed.sum()),on_changed=int(both[changed].sum()),abs_error=int(np.abs(v-actual).sum()),single=int(u.sum())))
                hit.append(both)
    return results,hit
def event_check(x,y):
    rows=[]
    for g in range(16,24):
        truth=verified(g,'truth')
        ctr=Counter()
        for i,pair in enumerate(truth):
            for b,t in enumerate(pair):
                a,h,base,ex,s,d,f,j,armor,hp=x[g,i,b]
                lethal=(a+s)*h>=armor+hp
                exhausted=any(e[0]==2 for e in t['events'])
                received=any(e[0]==3 and e[1]==22 for e in t['events'])
                missing=base+d+ex*f!=y[g,i,b,1]
                assert bool(missing)==bool(f and ex and lethal)
                assert bool(received)==bool(f and exhausted)
                ctr[bool(lethal),bool(exhausted),bool(missing),bool(received)]+=1
        for (kill,exhaust,miss,got),n in ctr.items():
            rows.append(dict(group=g,lethal=kill,burn=exhaust,miss=miss,response=got,count=n))
    table('card-events',rows)
def go():
    x,y=arrays();event_check(x,y)
    print('counts',Counter(n for n,w in all_terms(8,5)),flush=True)
    rows=[];hits=[]
    for seed in SEEDS4:
        t=time.time();keys,idx=orders(seed)
        for n in (1,4,16,64,128):
            part,v=fit(seed,n,keys,idx,x,y)
            rows+=part;hits+=v
        print(seed,round(time.time()-t,2),flush=True)
        safety()
    put(D/'cards/exhaustive.gz',rows)
    save_np(D/'cards/exhaustive.npz',both=np.array(hits))
    for n in (1,4,16,64,128):
        print(n,*[round(np.mean([a['both']/128 for a in rows if a['shots']==n and not a['extra'] and a['method']==m and a['endpoint']==ep]),4)for ep,m in ((0,'enum'),(1,'enum'),(1,'gate'))])
if __name__=='__main__':
    with job('card-fit'):go()
