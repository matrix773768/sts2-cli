"""Typed constraint propagation with final-integer evidence only; no program labels."""
from weak_candidates import *
# f in [max,min,sum,range]. Test combinations before or after reducing.
EMPTY=-2147483648
CHOICES=[(0,0),(0,1)]+[(stage,kind)for stage in [0,1]for kind in range(2,8)]
FILTERS=[(cost,cover) for cost in [0,1,2] for cover in [0,1,2]]
def combine(t,a,b):
    if t==0:return a
    if t==1:return b
    if t==2:return a+b
    if t==3:return a-b
    if t==4:return b-a
    if t==5:return np.maximum(a-b,0)
    if t==6:return np.maximum(b-a,0)
    if t==7:return a*b
    raise ValueError(t)
def fold(a,k,ids):
    v=a[...,ids]
    if k==0:return v.max(-1)
    if k==1:return v.min(-1)
    if k==2:return v.sum(-1)
    return v.max(-1)-v.min(-1)
@lru_cache(None)
def subsets(n):
    return np.array([[(i>>j)&1 for j in range(n)]for i in range(1,1<<n)],np.int64)
def evaluate(x,mask,pack,f,body,A,B,C,roles):
    def lift(v):return v@subsets(len(x)).T if pack else v
    chosen=np.ones((1<<len(x))-1 if pack else len(x),bool)
    for k,c,w in ((mask[0],x[:,roles['cost']],x[0,roles['energy']]),(mask[1],C,x[0,roles['threshold']])):
        if k:
            if c is None:return EMPTY
            xx=lift(c)
            chosen&=xx<=w if k==1 else xx>=w
    if not chosen.any():return EMPTY
    post,kind=body
    if not post:return fold(lift(combine(kind,A,B)),f,chosen)
    return combine(kind,fold(lift(A),f,chosen),fold(lift(B),f,chosen))
def fit_basic():
    _,gs,ds,rs,h=initial()
    note=js(HOME/'full/note.json')
    z=HOME/'full/candidates.gz'
    assert fh(z)==note['results'] and len(note['ok'])==1
    k=note['ok'][0]
    masks,fs=h[k]
    models=defaultdict(list)
    for i,j,*fields,m in unpack(z):
        if m>>k&1:models[i].append(instantiate(j,fields))
    return models,dict(first=ds[0],mask={j:(m,0)for j,m in zip(gs,masks)},roles=js('weak-input.json')['roles'],reduction=fs,bodies={rs[0]:[(0,0),(0,0)]})
def choose_relation(model,examples,active):
    # A relation may require looking up one hidden bit. Pay one extra structural term to split.
    result={}
    for k,batches in active.items():
        if k in model['bodies']:continue
        err=np.zeros((2,len(CHOICES)),np.int64);n=[0,0]
        for q,alarm,x,v in batches:
            cost=model['mask'].get(q[4])
            if not cost or q[1]<0 or q[0]not in examples or q[1]not in examples:continue
            if q[2]>=0 and q[2]not in examples:continue
            a,b,c=[interpret(examples[t],x)if t>=0 else None for t in q[:3]]
            f=model['reduction'][q[6]];pack=q[5]!=model['first']
            for j,expr in enumerate(CHOICES):
                err[alarm,j]+=int(evaluate(x,cost,pack,f,expr,a,b,c,model['roles'])!=v)
            n[alarm]+=1
        if min(n)==0:continue
        zero,one=[int(t.argmin())for t in err]
        direct=err.sum(0)
        if direct.min()<=err[0,zero]+err[1,one]+1:
            zero=one=int(direct.argmin())
        result[k]=dict(keys=n,errors=err.tolist(),selected=[CHOICES[zero],CHOICES[one]])
        model['bodies'][k]=result[k]['selected']
    return result
def solve_words(models,model,rel):
    resolved={i:pool[0]for i,pool in models.items()if len(pool)==1}
    choices={};data=[];status={}
    for i,pool in models.items():
        if i in resolved:continue
        entries=[]
        for k,group in rel.items():
            if k not in model['bodies']:continue
            for q,s,x,y in group:
                if q[1]<0 or i not in q[:2]or q[1-q.index(i)]not in resolved:continue
                key=q[1-q.index(i)]
                other=interpret(resolved[key],x)
                arr=np.stack([interpret(e,x)for e in pool],0)
                a,b=(other,arr)if q[1]==i else(arr,other)
                pred=evaluate(x,model['mask'][q[4]],False,model['reduction'][q[6]],model['bodies'][k][s],a,b,None,model['roles'])
                right=np.broadcast_to(np.asarray(pred)==y,(len(pool),))
                entries.append(right)
        assert entries
        mat=np.stack(entries)
        count=mat.sum(0)
        remaining=mat.cumprod(axis=0).sum(1)
        chosen=int(count.argmax())
        winners=np.where(count==count.max())[0].tolist()
        status[i]=dict(pool=len(pool),roots=len(entries),max=int(count.max()),after=remaining.tolist(),survivors=winners,chosen=chosen)
        choices[i]=[pool[v]for v in winners]
        for n,u in enumerate(remaining):data.append(dict(word=i,root=n+1,initial=len(pool),compatible=int(u)))
    table('weak-word',data)
    return {i:choices.get(i,[p[0]])for i,p in models.items()},status
def guards(model,examples,rows):
    scores={}
    for k in sorted({q[4]for q,_,_,_ in rows}):
        if k in model['mask']:continue
        err=np.zeros(len(FILTERS),np.int64);n=0
        for q,s,x,y in rows:
            if q[4]!=k or q[3]not in model['bodies']or q[2]<0:continue
            a,b,c=[interpret(examples[t],x)if t>=0 else None for t in q[:3]]
            for j,op in enumerate(FILTERS):
                value=evaluate(x,op,q[5]!=model['first'],model['reduction'][q[6]],model['bodies'][q[3]][s],a,b,c,model['roles'])
                err[j]+=int(value!=y)
            n+=1
        if n:
            model['mask'][k]=FILTERS[int(err.argmin())]
            scores[k]=dict(n=n,errors=err.tolist(),mask=model['mask'][k])
    return scores
def grouping(rows):
    data=defaultdict(list)
    for row in rows:data[row[0][3]].append(row)
    return data
def fit():
    pool,model=fit_basic()
    rows=[[(q,s,np.array(x,np.int64),y)for j,q,(s,x),y in read_train()if j==stage]for stage in range(3)]
    relations=grouping(rows[0])
    single={a:v[0]for a,v in pool.items()if len(v)==1}
    log=[]
    t=time.perf_counter()
    rel=choose_relation(model,single,relations)
    refined,status=solve_words(pool,model,relations)
    print('remaining',{k:(v['pool'],len(v['survivors']),v['chosen'],v['max'],v['roots'])for k,v in status.items()})
    put(HOME/'refine.json',dict(before=pool,after=refined,evidence=status))
    vals={k:p[0]for k,p in refined.items()}
    for j in range(3):
        legal=[v for v in rows[j]if v[0][3]in model['bodies']]
        mask=guards(model,vals,legal)
        if j:rel=choose_relation(model,vals,grouping(rows[j]))
        print(j,[(k,v['selected'],v['keys'])for k,v in rel.items()],mask)
        log.append(dict(stage=j,relations=rel,mask=mask))
        put(HOME/f'values{j}.json',dict(model,slots=vals))
        safety()
    put(HOME/'decisions.json',log)
    put(HOME/'weak-lock.json',dict(content={f:fh(HOME/f)for f in ('decisions.json','refine.json','values0.json','values1.json','values2.json','training.gz')},source={f:fh(f)for f in ['weak_candidates.py','weak_scan.cpp','weak_logic.py','numbers_io.py']},elapsed=time.perf_counter()-t))
if __name__=='__main__':
    with job('weak-fit'):fit()
