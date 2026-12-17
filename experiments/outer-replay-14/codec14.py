"""Public-only RP12 features with one fixed padding/layout for every subpool."""
from base14 import *
import risk12 as r
from risk12 import np,torch,Batch8
from bv_features import Batch
from itertools import product
from collections import defaultdict
from functools import lru_cache
import gc
CACHE=JOB/'features'
def stream_states(path,rows,train):
    items=[None]*(4*len(rows))
    features=[None]*len(rows)
    buckets=defaultdict(list)
    for i,z in enumerate(rows):
        q=z['q']
        buckets[(z['source']=='new',q['tag'],q['seed'])].append(i)
    members=fast(LAST/'membership.json.gz') if train else []
    for n,((new,tag,s),idx) in enumerate(sorted(buckets.items())):
        if n%300==0:
            safe()
            print(path,n,len(buckets),round(elapsed(),2),flush=True)
        root=HIST13 if new else OLD
        data={u['id']:u for u in fast(root/'library'/tag/f'{s}.json.gz')['db']}
        for i in idx:
            z=rows[i];q=z['q']
            u=data[q['id']]
            assert sig(u)==q['digest'] and len(u['menus'])==1 and u['keys']['input']==q['input']
            assert q['n']==(1 if train else 4) and len(z['y'])==4*q['n']
            states=[r.view(u,(k,)) for k in range(4)]
            if train:
                m=members[i]
                assert m['index']==1+i and all(q[k]==m[k] for k in ('id','seed','input','act','floor','enemy','build'))
                assert m['task']==z['task'] and m['receipt']==z['receipt']['sha256']
                assert m['post']==[sig(v) for v in states]
            for k,v in enumerate(states):items[i*4+k]=(v,q['enemy'])
            st=u['start']
            features[i]=[q['region'],len(st['deck']),st['max'],len(st['relics'])]
    data=r.make_set(items,[np.asarray(z['y']).reshape(4,-1).mean(1) for z in rows],'cpu')
    return data,features

def historical(panel):
    z=fast(HIST13/'design/unscored.json.gz')[panel]
    expected=read(LAST/'identity.json')['inputs'][panel]
    result=[];layout=[]
    for q in z:
        s,tag,_=q['id'].split('_',2)
        roots={u['id']:u for u in fast(HIST13/'library'/tag/(s+'.json.gz'))['db']}
        u=roots[q['id']]
        assert sig(u)==q['digest']
        if panel=='held':
            seq=[r.view(u,(j,)) for j in range(4)]
            result.extend((v,e) for e in q['enemies'] for v in seq)
        else:
            for d0 in (1,2,3):
                a=roots[q['id'][:-1]+str(d0)]
                assert a['start']==u['start'] and a['menus']==u['menus'][:d0]
                result.extend((r.view(a,moves),q['enemy']) for moves in product(range(4),repeat=d0))
        layout.append(dict(id=q['id'],count=len(result)))
    assert sig(layout)==expected['layout'] and sig([sig(v) for v in result])==expected['input']
    return (r.batch(result,'cpu'),None,None)

def payload(data):
    pack,y,s=data
    keys=('ids','group','tags','nums','rt','rn','res','qt','et','en','roster','ctx')
    return dict(core=[getattr(pack.core,k) for k in keys],keys=pack.keys,queries=pack.queries,
                res=pack.res,h=pack.h,y=y,scale=s,encoded=pack.encoded)
def restore(v):
    pack=object.__new__(Batch8)
    pack.core=Batch(v['core'])
    for k in ['keys','queries','res','h','encoded']:setattr(pack,k,v[k])
    pack.device=pack.h.device
    return pack,v['y'],v['scale']
def cached(name,device='cpu'):
    ref=read(CACHE/(name+'.json'))
    p=CACHE/(name+'.pt')
    assert ref['sha']==sha(p) and ref['order']==sha(ORDER)
    return restore(torch.load(p,weights_only=True,map_location=device))
def encode():
    fixed()
    r.configure('cpu')
    gc.disable()
    order=fast(ORDER)
    assert order['sizes']==[2999,5998,11996,23992] and len(order['dev'])==400
    assert r.CFG==read(LAST/'rules.json')['fit']['recipe']
    for key in ('train','dev','held','transfer'):
        safe()
        f=CACHE/(key+'.json')
        if f.exists():
            cached(key);continue
        t=time.perf_counter()
        if key in ('train','dev'):
            data,features=stream_states(key,order['items' if key=='train' else 'dev'],key=='train')
            if key=='train':put(CACHE/'fields.json.gz',features)
        else:data=historical(key)
        safe()
        p=CACHE/(key+'.pt')
        obj=payload(data)
        if not p.exists():atomic(p,lambda f:torch.save(obj,f))
        other=restore(torch.load(p,weights_only=True,map_location='cpu'))
        probe=torch.arange(0,len(data[0].h),max(1,len(data[0].h)//500))
        def tensors(a):
            u,v,w=a[0].get(probe)
            return [*u,v,*w,a[0].h[probe]]+([] if a[1] is None else list(a[1:]))
        assert all(torch.equal(a,b) for a,b in zip(tensors(data),tensors(other),strict=True))
        rec=dict(sha=sha(p),bytes=p.stat().st_size,n=len(data[0].h),order=sha(ORDER),
           distinct=data[0].encoded,seconds=time.perf_counter()-t,codec=sha(HOME/'codec14.py'))
        put(f,rec)
        print(key,rec,flush=True)
        del obj,data,other
        gc.collect()
