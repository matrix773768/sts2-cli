"""Cold predictions, retaining tensors and exposure, with no optimization or selection."""
from run121 import *
from train12 import all_scores
def exposure(seed):
    trials={a:read(BASE/f'models/{a}{seed}/train.gz')for a in 'CNM'}
    assert len({v['snapshots']['0']['parameters']for v in trials.values()})==1
    for j in range(STEPS):
        s=[t['steps'][j]for t in trials.values()]
        for k in ('values','legacy','time','pairs'):
            assert len({tuple(a['req'][k])for a in s[int(k in ('time','pairs')):]})==1
        assert s[1]['p4']is None and all(s[i]['p4']is not None for i in (0,2))
    simple=New('train','time');paired=New('train','pairs')
    keys=defaultdict(list);pairs=Counter();op=Counter();den=Counter()
    for z in trials['M']['steps']:
        for k in z['req']['time']:
            key=simple.keys[k][2]
            for q in simple.qs[k]:
                if q['window']==2:assert q['op']!='joint'
                if q['window']==4 and q['other']is not None:assert q['other']>q['target']
                op[q['op']]+=1
                keys[q['task']].append(key)
        for i in z['req']['pairs']:
            a=paired.keys[2*i];pairs[a[2]]+=1;den[a[6]]+=1
    assert min(len(set(keys[q]))for q in ('Q5','Q6'))>=64 and len(pairs)>=128
    print(seed,len(pairs),den,{q:len(set(k))for q,k in keys.items()},op,flush=True)
    save(BASE/f'learn/exposure{seed}.gz',dict(op=op,by=den,roots={q:Counter(k)for q,k in keys.items()},paired=pairs))
@torch.inference_mode()
def quote(arm,seed,step,sources):
    t=time.monotonic();m=loadmodel(arm,seed,step)
    values,abilities,oldpairs,panels,pairs=sources
    v=all_scores(values,m)
    pred=all_scores(abilities,m)['f'].numpy()
    cand=torch.cat([legacy(m,oldpairs,i)['f'][:,0]for i in torch.arange(oldpairs.size).split(64)]).numpy()
    def direct(d,reverse=False):
        ix=torch.arange(d.size)
        if reverse:ix=ix.flip(0)
        result=torch.cat([d.predict(m,i)['new']for i in ix.split(64)])
        return (result.flip(0)if reverse else result).numpy()
    paired=direct(pairs)[:,0];rev=direct(pairs,True)[:,0]
    assert np.allclose(paired,rev,rtol=1.e-5,atol=1.e-6)
    a,b=paired[::2]-paired[1::2],rev[1::2]-rev[::2]
    assert np.max(abs(a+b))<2.e-6
    yi=direct(panels)
    out=dict(value=v['mu'].numpy(),stage=v['stage'].numpy(),ability=pred,old=cand,time=yi,pairs=paired,swap=rev,
             clock=time.monotonic()-t,parameters=tensor_digest(m.parameters()),active=m.enable)
    return out
def predict(seed):
    seed=int(seed);guard();exposure(seed)
    sources=(Values('dev'),Batch('ability','dev'),Batch('pairs','dev'),New('dev','time'),New('dev','pairs'))
    for a in 'FCNM':
        for j in ([0]if a=='F'else [1,60,120,240]):
            path=BASE/f'learn/{a}{seed}_{j}.gz'
            if path.exists():continue
            v=quote(a,seed,j,sources)
            save(path,v);print(a,seed,j,v['clock'],flush=True)
if __name__=='__main__':
    for s in sys.argv[1:]:predict(s)
