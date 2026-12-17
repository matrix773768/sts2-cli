"""Optional RP12 historical check. No pooling of the two sources and no new selection."""
from inference14 import *
from pools14 import digest
A13=HOME.with_name('outer-replay-13a')/'results'
def lookback(k):
    inputs=[];qmeta=[]
    history=fast(OLD/'model/predictions.json.gz')
    lock=history['main' if k==0 else 'transfer']
    roots=fast(A13/f'inputs{k}.json.gz')
    for row in lock['rows']:
        q=row['question']
        s,tag,_=q['id'].split('_',2)
        recs={v['id']:v for v in fast(OLD/'library'/tag/(s+'.json.gz'))['db']}
        root=recs[q['id']]
        assert sig(root)==q['digest']
        if k:
            for length in [1,2,3]:
                u=recs[q['id'][:-1]+str(length)]
                assert u['start']==root['start'] and u['menus']==root['menus'][:length]
                inputs.extend((r.view(u,p),q['enemy']) for p in product(range(4),repeat=length))
        else:inputs.extend((r.view(root,(p,)),e) for e in q['enemies'] for p in range(4))
        qmeta.append(q)
    assert sig([sig(x) for x in inputs])==lock['input']
    worlds=np.array([q['seed'] for q in roots])
    assert np.array_equal(worlds,[v['seed'] for v in qmeta[::2 if k else 1]])
    if k:
        with np.load(A13/'observed12.npz') as a:
            assert np.array_equal(worlds,a['world'])
            y=a['loss']
        keep=np.ones(len(worlds),bool)
    else:
        with np.load(R12/'results/panel.npz') as a:
            assert np.array_equal(worlds,a['world'])
            y=a['net']
        bad=set(worlds[~np.isfinite(y).all((1,2,3,4))])
        assert bad=={1841300213}
        keep=np.asarray([s not in bad for s in worlds])
    assert len(set(worlds[keep]))==(16 if k else 163) and np.isfinite(y[keep]).all()
    return inputs,worlds,keep,y
def prepare():
    safe()
    gc.disable()
    assert read(JOB/'start.json')['prev']==PREVHASH
    guard=read(HIST13.parents[1]/'outer-replay-13a/main/closed.json')
    assert sha(A13/'manifest.json')==guard['manifest']
    for k in ['inputs0.json.gz','inputs12.json.gz','scores0.npz','scores12.npz','observed12.npz']:
        assert sha(A13/k)==read(A13/'manifest.json')[k]
    assert sha(R12/'results/panel.npz')==read(R12/'results/manifest.json')['panel.npz']
    assert sha(OLD/'model/predictions.json.gz')==fast(OLD/'inventory.json.gz')['model/predictions.json.gz'][1]
    r.configure('cpu')
    z=fast(ORDER)
    used={v['q']['seed'] for v in z['items']+z['dev']}
    used.update(v['seed'] for batch in fast(LAST/'roots.json.gz').values() for v in batch)
    seen=set()
    info=[]
    for k in (0,12):
        xs,w,keep,y=lookback(k)
        assert not set(w)&(used|seen)
        seen.update(w)
        batch=r.batch(xs,'cpu')
        with np.load(A13/f'scores{k}.npz') as a:
            assert a['models'][0]=='V7'
            old=a['prediction'][:,:,0]
        for i,s in enumerate(r.RUNS):
            predicted=r.pred(r.load(s),batch).reshape(len(w),2,-1)
            assert np.array_equal(old[:,:,i],predicted)
        obj=payload((batch,None,None))
        h=atomic(CACHE/f'old{k}.pt',lambda f:torch.save(obj,f))
        info.append(dict(key=k,sha=h,worlds=len(set(w[keep])),eligible=int(keep.sum()),natural=len(w),
                input=sig([sig(x) for x in xs]),world_hash=digest(w[keep]),dose=int(y.shape[-1])))
        print('compatible',k,info[-1],flush=True)
    emit('lookback.json',dict(source='used before, same N protocol; RP12 eight keys per fold',
        panels=info,overlap=0,rule='full and half fixed last only. Average per enemy then per world. Report separately.'))
if __name__=='__main__':prepare()
