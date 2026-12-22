"""Sample streams and checkpoints for statistical induction. Generation uses the stored tree."""
from assoc import compile_model,Honest
from memory import *
def subset(z,seed,step,cap):
    assert step in (2048,2304,6144,6528,12288)
    rng=np.random.default_rng(718157+seed)
    out=[]
    for level,begin,finish in ((0,0,2048),(1,2048,6144),(2,6144,12288)):
        if step<=begin:break
        ids=[i for i,(j,q,s,c)in enumerate(z)if j==level and (not cap or max(q[1:3])>=0)]
        n=min(len(ids),cap)if cap else len(ids)
        take=n if step>=finish else (n+15)//16
        out.extend(map(int,rng.permutation(ids)[:take]))
    return out
def fitone(z,seed,step,cap):
    ids=subset(z,seed,step,cap)
    u=[z[i][1:]for i in ids]
    t=time.perf_counter()
    m=compile_model(u)
    dt=time.perf_counter()-t
    ctrl=Honest(m)
    from sparse import swap
    rebuilt=sum(expand(ctrl.keys,q,ctrl.skeleton(q,s))==swap(c,None,canon=True) for q,s,c in u)
    return dict(step=step,seed=seed,cap=cap,n=len(u),unique=len({c for q,s,c in u}),keys=len(m['keys']),labels=sum(len(c)for q,s,c in u),rebuild=rebuilt,weights=sha(raw(m)),stream=sha(raw(ids)),elapsed=dt,model=m)
def file(seed,step,cap):return D/'bind'/str(cap)/str(seed)/('%05d.json'%step)
def store_one(seed,step,cap,x):
    y={k:v for k,v in x.items() if k!='elapsed'}
    y['files']={k:fh(k)for k in ('bind.py','assoc.py','memory.py','factor.py','induce.py','sparse.py','api.py','common.py')}
    put(file(seed,step,cap),y)
def dev():
    p=check();z=training()
    d=pool_rows(visible('development'))
    rows=[]
    for seed in [30011,30029,30047,30059,30071]:
        t=time.time()
        for cap in (16,32,64,128,0):
            for step in (2048,6144,12288):
                x=fitone(z,seed,step,cap)
                m=x['model']
                v=dev_score(Honest(m).generate,d)
                store_one(seed,step,cap,x)
                put(file(seed,step,cap).with_suffix('.dev.gz'),v)
                rows.append({**{k:v for k,v in x.items() if k!='model'},'controls':m['seen'],'conflicts':m['conflict'],**v['summary']})
        print(seed,round(time.time()-t,2),flush=True)
        safety()
    table('bind-dev',rows)
    for cap in (16,32,64,128,0):
        for step in (2048,6144,12288):
            sub=[r for r in rows if r['cap']==cap and r['step']==step]
            print(cap,step,*[round(np.mean([a[k]for a in sub]),2) for k in ('early','late','core','familiar','fresh','keys','labels')])
if __name__=='__main__':
    with job('bind-dev'):dev()
