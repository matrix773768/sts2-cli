"""Stage-specific string models. Ancestors shuffled once, no access to future examples."""
from common import *
from factor import *
def stage_rows(z,seed,step):
    steps=js('plan.json')['steps']
    assert step in steps
    rng=np.random.default_rng(718157+seed)
    out=[]
    for j,base in enumerate((0,2048,6144)):
        if step<=base:break
        pool=[a[1:] for a in z if a[0]==j]
        n=len(pool)
        ids=rng.permutation(n)
        limit=n if step in (2048,6144,12288) or step>=(2048,6144,12288)[j] else (n+15)//16
        out.extend(pool[i]for i in ids[:limit])
    return out
def get_model(method,rows):
    keys=lexicon(rows)
    return learn(rows,method,keys)
def adapt_memory(model,support):
    # Find the unknown slot by fitting demonstrated calls to the predicted unexpanded scaffold.
    ctrl=Controller(model)
    votes=defaultdict(Counter)
    for q,s,c in support:
        code=ctrl.skeleton(q,s)
        holes=[k for k in q[:3]if k>=0 and k not in ctrl.keys]
        if len(holes)!=1:continue
        k=holes[0];tok=ROLE[q[:3].index(k)]
        tmp=dict(ctrl.keys);tmp[k]=(tok,)
        frame=expand(tmp,q,code)
        if tok not in frame:continue
        val=invert(c,frame,tok)
        if val:votes[k][val]+=1
    for k,v in votes.items():ctrl.keys[k]=v.most_common(1)[0][0]
    return ctrl
def path_for(method,seed,step):
    return D/'grammar'/method/str(seed)/('%d.json'%step)
def run_memory(method,seed,step,z,dev=None):
    r=stage_rows(z,seed,step)
    f=path_for(method,seed,step)
    t=time.perf_counter()
    model=get_model(method,r)
    dur=time.perf_counter()-t
    net=Controller(model)
    train_correct=sum(expand(net.keys,q,net.skeleton(q,s))==c for q,s,c in r)
    info=dict(seed=seed,method=method,step=step,model=model,programs=len(r),labels=sum(len(c)for q,s,c in r),rebuild=train_correct,stream=sha(raw(r)),weights=sha(raw(model)),files={i:fh(i) for i in ('api.py','memory.py','factor.py','induce.py','common.py')})
    put(f,info)
    if dev is not None:
        v=dev_score(net.generate,dev)
        put(f.with_suffix('.dev.gz'),v)
        return dict(seed=seed,method=method,step=step,elapsed=dur,programs=len(r),labels=info['labels'],rebuilt=train_correct,patterns=model['seen'],price=model['price'],ambiguities=model['conflict'],scheme=json.dumps(model['scheme']),weights=info['weights'],**v['summary'])
def batch(methods,seeds,dev=False):
    p=check()
    assert all((s in p['seeds'])!=dev for s in seeds)
    rows=pool_rows(visible('development')) if dev else None
    z=training()
    out=[]
    for seed in seeds:
        for j in p['steps']:
            for m in methods:
                y=run_memory(m,seed,j,z,rows)
                if dev:out.append(y)
    if dev:
        table('memory-dev',out)
        for x in out:print(*[x[k]for k in ('seed','method','step','early','late','core','rebuilt','programs')])
if __name__=='__main__':
    with job('memory-dev'):batch(['table','full'],[30011,30029],True)
