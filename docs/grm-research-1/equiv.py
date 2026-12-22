"""Controlled changes to the way a demonstration is written. No exam or new candidate slot."""
from lab import *
import bind
from assoc import association,learn,Honest,compile_model,UNARY,BINARY
from api import *
from common import check,visible,predict,pool_rows
from cpu import run
from induce import compress,ROLE
Q=D/'equiv'
SEEDS=[30011,30029,30047,30059,30071]
METHODS=['leaves','tree','roles']
REVERSE={CODE[a]:CODE[b]for a,b in [('le','ge'),('ge','le'),('+','+'),('*','*')]}
def transform(code,rng=None,p=0):
    pieces=[];stack=[]
    for t in code:
        if 2<=t<=CODE['target']or t in ROLE:
            stack.append((t,))
        elif t in UNARY and stack:
            stack[-1]+=(t,)
        elif t in BINARY and len(stack)>=2:
            b=stack.pop();a=stack.pop()
            if t in REVERSE:
                if rng is not None:turn=rng.random()<p
                else:turn=t==CODE['ge']or (t==REVERSE[t]and b<a)
                if turn:t=REVERSE[t];a,b=b,a
            stack.append(a+b+(t,))
        else:
            pieces.extend(stack);stack.clear();pieces.append((t,))
    pieces.extend(stack)
    return tuple(v for seg in pieces for v in seg)
def train(z,method):
    if method=='leaves':return compile_model(z)
    normalized=[(q,w,transform(program))for q,w,program in z]
    keys=association(normalized)
    if method=='tree':return learn(normalized,'full',keys)
    # Empty key table prevents a second accidental factor match on already compressed tokens.
    rewritten=[(q,w,transform(compress(keys,q,program)))for q,w,program in normalized]
    m=learn(rewritten,'full',{})
    m['keys']=sorted(keys.items())
    return m
def key(s,p):return f'{s}-{p}'
def acquire():
    check()
    assert not (X/'freeze.json').exists()
    data=visible('training');dev=pool_rows(visible('development'))
    main=np.array([k.startswith(('early|','late|'))for k,j,q,w,y in dev])
    assert main.sum()==2448
    records=[];scope={}
    for seed in SEEDS:
        for rate in [0,5,50]:
            start=time.perf_counter()
            rng=np.random.default_rng(5411+seed)
            z=[];changed=[];versions=[]
            for stage,q,w,y,code in data:
                c=transform(code,rng,rate/100)
                changed.append(list(c)!=code)
                assert len(c)==len(code)and run(c,w)[:2]==(y,0)
                assert transform(c)==transform(code)
                z.append((stage,Question(*q),w[3],c));versions.append(c)
            folder=Q/key(seed,rate)
            meta=dict(examples=put(folder/'teacher.gz',versions),groups={})
            for cap in [32,0]:
                ids=bind.subset(z,seed,12288,cap)
                scope0=np.array(changed)[ids]
                inputs=[z[j][1:]for j in ids]
                for method in METHODS:
                    tic=time.perf_counter()
                    m=train(inputs,method)
                    seconds=time.perf_counter()-tic
                    model=Honest(m)
                    codes,num=predict(model.generate,[(q,w[3])for k,j,q,w,y in dev])
                    res=[run(c,w)for c,(_,_,_,w,_)in zip(codes,dev)]
                    hit=np.array([v.status==0 and v.answer==row[-1]for v,row in zip(res,dev)])
                    bad=np.array([v.status!=0 for v in res])
                    meta['groups'][f'{cap}-{method}']=put(folder/f'{cap}-{method}.gz',dict(model=m,codes=codes,scores=res))
                    records.append(dict(seed=seed,percent=rate,per_class=cap,method=method,n=len(ids),changed=scope0.sum(),keys=len(m['keys']),conflict=m['conflict'],ok=hit[main].sum(),core=main.sum(),invalid=bad[main].sum(),all_ok=hit.sum(),total=len(hit),seconds=seconds,physical=sum(num)))
            meta['seconds']=time.perf_counter()-start
            scope[key(seed,rate)]=meta
            print(now(),seed,rate,[r['ok']for r in records[-6:]],flush=True)
            safety()
            if left()<7000 or (X/'PAUSE').exists():raise InterruptedError()
    print(put('equiv-account.json',dict(parts=scope,identity=fh('equiv-lock.json'),summary=table('equiv-summary',records))))
if __name__=='__main__':
    mode=sys.argv[1]
    with job('equiv-'+mode):
        if mode=='plan':
            check()
            print(put('equiv-lock.json',dict(at=now(),files={k:fh(k)for k in 'equiv.py EQUIVALENCE.md assoc.py sparse.py memory.py factor.py induce.py common.py api.py cpu.py bind.py audit_exam.py visible.json'.split()},seeds=SEEDS)))
        else:
            assert mode=='run'and all(fh(k)==v for k,v in js('equiv-lock.json')['files'].items())
            acquire()
