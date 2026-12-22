from exact_meter import *
from sum_acquire import TOP,dataset,SETTINGS,meta,SEEDS
from integer_check import truth_all,execute
STREAMS=('44017-passive','44017-mixed',*[f'{s}-disagree'for s in SEEDS])
STEP=48
def inputs(d):
    f=js(d/'complete.json')
    assert fh(d/'receipt.npz')==f['receipt']
    packets=get_np(d/'receipt.npz')
    assert np.all(np.diff(np.sort(packets['queries'],2),axis=2)>0)
    answer=packets['answers']
    v=answer[:,:5].sum(1,keepdims=True)
    assert (v%4==0).all()
    first=v//4-answer[:,:5]
    f0=np.hstack([first,answer[:,5:]-first[:,:3].sum(1,keepdims=True)])
    last=None
    for r in f['records']:
        n=r['n'];dest=d/f'{n}.npz'
        assert fh(dest)==r['digest']
        obj=get_np(dest)
        if last is not None:assert np.array_equal(obj['support'][:,:len(last[0])],last)
        assert np.array_equal(obj['observed'],f0[:,:n])
        last=obj['support']
    return last,f0
def trial(key):
    assert key in STREAMS
    assert fh('exact-study.json')==js(EX/'identity.json')['plan']
    assert all(fh(k)==v for k,v in js('exact-study.json')['source'].items())
    dest=EX/key
    if (dest/'done.json').exists():return
    data=dataset(*SETTINGS)
    assert meta(*data)==js('sum-lock.json')['meta']
    known=data[2][:,:,:192]
    ids,v=inputs(TOP/key)
    assert ids.shape==v.shape==(912,64)
    seq=[(m[:,idx],y)for m,idx,y in zip(known,ids,v)]
    paths=[];start=time.perf_counter()
    for i in range(0,len(seq),STEP):
        f=dest/f'{i}.gz'
        block=seq[i:i+STEP]
        if f.exists():
            a=unpack(f)
            assert a['receipt']['observations']==sha(('\n'.join(pack(x,b)for x,b in block)+'\n').encode())
        else:
            items,note=batch(block)
            assert all(w['stages']['64'][1]for w in items)
            put(f,dict(answers=items,receipt=note))
        paths.append(fh(f))
        safety()
        if left()<8150 or (X/'PAUSE').exists():return
    print(now(),key,round(time.perf_counter()-start,2),put(dest/'done.json',dict(versions=paths,input=fh(TOP/key/'complete.json'),plan=fh('exact-study.json'))),flush=True)
def answers(key):
    z=EX/key;cfg=js(z/'done.json')
    assert fh(TOP/key/'complete.json')==cfg['input']
    assert cfg['plan']==fh('exact-study.json')
    q=[];time0=[]
    for j,version in enumerate(cfg['versions']):
        path=z/(str(j*STEP)+'.gz');assert fh(path)==version
        b=unpack(path);q.extend(b['answers']);time0.append(b['receipt'])
    assert len(q)==912
    return q,time0
def analyze():
    data=dataset(*SETTINGS)
    truth_all(data)
    cases,pos,x,y,_=data
    rows=[];pair=[];work=[];witness=[]
    for key in STREAMS:
        name,policy=key.split('-');rs,log=answers(key)
        idx,target=inputs(TOP/key)
        count=sum(u['test']for u in rs)
        work.append(dict(source=key,programs=count,tests=sum(sum(u['comparisons'])for u in rs),search_ms=sum(u['ms']for u in rs),total_s=sum(u['elapsed']for u in log),child_cpu=sum(u['cpu']for u in log)))
        assert (target==np.take_along_axis(y,idx,1)).all()
        for n in STEPS:
            w=[]
            for i,r in enumerate(rs):
                k,how,short=r['stages'][str(n)]
                q=x[i];check=idx[i,:n];v=y[i]
                pred=np.stack([word(a,q)for a in short])
                assert (pred[:,check]==v[check]).all()
                ok=(pred[:,192:]==v[192:]).all(1)
                conflict=(pred[:,192:]!=pred[0,192:]).any()
                assert 1<=k<=cases[i][0]
                w.append([k,how,bool(ok[0]),bool(ok.any()),int(n==16 and how>16),conflict,how==1,how==1 and not ok[0],k<cases[i][0]])
                if n==16 and how==1 and not ok[0]and len(witness)<6:
                    witness.append(dict(policy=key,k=cases[i][0],form=cases[i][1],index=i,shortest=short[0],word_length=k,first_disagree=int((pred[0,192:]!=v[192:]).argmax())))
            a=np.array(w,dtype=np.int64)
            level=np.array(cases)[:,0]
            for k in [0,3,4,5,6]:
                j=np.flatnonzero(level>=0 if not k else level==k)
                z=a[j];hit=z[:,2]
                rows.append(dict(source=key,n=n,arity=k,total=len(z),correct=sum(hit),smallest=z[:,0].sum(),one=z[:,6].sum(),one_incorrect=z[:,7].sum(),short=z[:,8].sum(),at_least_one=z[:,3].sum(),over16=(z[:,1]>16).sum(),conflict=z[:,5].sum(),max_count=z[:,1].max()))
            for seed in ([int(name)]if policy=='disagree'else SEEDS):
                d=TOP/f'{seed}-{policy}'
                ix,tar=inputs(d)
                assert np.array_equal(ix,idx)and np.array_equal(tar,target)
                z=get_np(d/(str(n)+'.npz'))
                pred,_=execute(z['warm'],x,True)
                same=(pred[:,192:]==y[:,192:]).all(1)
                compatible=(np.take_along_axis(pred,idx,1)[:,:n]==target[:,:n]).all(1)
                assert np.array_equal(compatible,z['accepted'])
                for k in [0,3,4,5,6]:
                    ix=np.flatnonzero(level>=0 if not k else level==k)
                    b=same[ix];c=compatible[ix];l=a[ix,2]>0
                    pair.append(dict(policy=policy,seed=seed,dose=n,arity=k,n=len(ix),neural=b.sum(),enum=l.sum(),fixed=(l&~b).sum(),lost=(b&~l).sum(),searched=(~c).sum(),miss_unfit=(~c&~b).sum(),miss_fit=(c&~b).sum(),fits_but_enum_error=(c&~l&b).sum(),rescued_unfit=(~c&l&~b).sum()))
        safety()
    print(table('exact-cost',work),table('exact-summary',rows),table('exact-vs-ranker',pair),table('exact-conflict',witness))
    for r in rows:
        if r['n']==16 and r['arity']==0:print(r['source'],r['correct'],r['one'],r['one_incorrect'],r['conflict'])
def lock():
    names='EXHAUSTIVE.md ExactRead.cs exact-compiler.json exact-checked.json exact-pilot.json exact_run.py exact_meter.py exact_check.py exact_study.py integer_check.py sum-lock.json sum_run.py sum_acquire.py'.split()
    key=put('exact-study.json',dict(at=now(),source={k:fh(k)for k in names},streams=STREAMS,chunk=STEP,doses=STEPS))
    print(put(EX/'identity.json',dict(plan=key)))
if __name__=='__main__':
    for key in sys.argv[1:]:
        if left()<8250 or (X/'PAUSE').exists()or (X/'freeze.json').exists():break
        with job('exact-'+key):
            if key=='lock':lock()
            elif key=='score':analyze()
            else:trial(key)
