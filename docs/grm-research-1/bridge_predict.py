"""Public-only inference. Shared join index computed solely from the support, never on query values."""
from bridge_plan import *
def guard():
    assert not Path('PAUSE').exists()and not Path('freeze.json').exists()
    assert left()>6300
    safety()
def separate(x,y):
    rows,links=columns()
    i,j,k,p,q=rows
    t=plus(q,x[i],plus(p,x[j],x[k]))
    order=np.concatenate([s+np.argsort(-y[s:e])for s,e in [(0,16),(16,64)]])
    _,tags,_,_,_,_=enumerate_terms()
    table=np.full((2,144),2000000,np.int32)
    offset=0;used=0
    for op,a,b in links:
        ids=np.arange(offset,offset+len(a),dtype=np.int32)
        offset+=len(a)
        for j,v in enumerate(order):
            used+=len(a)
            matches=plus(op,t[:,v][a],t[:,v][b])==y[v]
            a=a[matches];b=b[matches];ids=ids[matches]
            if j==15 or j==63:
                np.minimum.at(table[int(j>15)],12*tags[a]+tags[b],ids)
            if not len(a):break
    assert offset==1731520
    return table,used
def catalog():
    verify_plan()
    source=get_np(B/'support.npz')
    tick=time.perf_counter()
    hist=[];vectors=[]
    for j,(x,y)in enumerate(zip(source['x'],source['y'])):
        if j%80==0:guard()
        pairlist,units=separate(x,y)
        hist.append(units);vectors.append(pairlist)
    print(put(B/'index.json',dict(digest=save_np(B/'index.npz',head=np.stack(vectors),cost=np.array(hist)),elapsed=time.perf_counter()-tick,units=sum(hist),n=len(vectors))))
def model():
    cfg=verify_plan()
    from inverse_fit import load
    from inverse_search import peel_batch,assemble
    from numeric_search import interp
    from flat import seed_all
    test=get_np(B/'support.npz')
    practice=get_np(B/'practice.npz')
    records={}
    for w,h in cfg['weights'].items():
        if left()<=6300:break
        seed=int(w);root=B/w
        assert h==fh(D/f'inverse-fit/extend/{w}/32768.pt')
        seed_all(seed)
        net=load('extend',seed,32768)
        for kind,src,n in [('p',practice,16),('a',test,16),('b',test,64)]:
            guard()
            note=root/(kind+'.json')
            if not note.exists():
                t=time.perf_counter()
                path,hits,_,_=peel_batch(net,src['x'][:,:,:n],src['y'][:,:n],9)
                d=time.perf_counter()-t
                out=dict(path=path,fit=(hits>0).any(1))
                if kind=='p':
                    accepted=[];part=np.zeros((256,12),bool)
                    for i,(schedule,x,y)in enumerate(zip(path,practice['x'],practice['y'])):
                        expr=assemble(schedule)
                        observed=interp(expr,x)
                        ok=np.all(observed==y)
                        accepted.append(ok)
                        if ok:part[i,sorted(fragments(expr))]=True
                    out.update(fragments=part,accepted=np.array(accepted))
                put(note,dict(identity=h,time=d,elapsed=time.perf_counter()-t,digest=save_np(note.with_suffix('.npz'),**out)))
                print(now(),w,kind,n,round(d,1),flush=True)
            assert js(note)['digest']==fh(note.with_suffix('.npz'))
            records[w+kind]=fh(note)
        state('composing previous solutions','numeric',f'{w} finished',None)
    assert records
    print(put(B/'paths.json',dict(paths=records,lock=fh('bridge-lock.json'))))
def variants(d,s):
    for n in SHOTS:
        lib=d[:n].any(0)
        a=np.zeros(12,bool);a[np.random.default_rng(s+714319).permutation(12)[:int(lib.sum())]]=True
        yield f'self{n}',lib
        yield f'random{n}',a
    yield 'none',np.zeros(12,bool)
    yield 'unlimited',np.ones(12,bool)
def fix():
    cfg=verify_plan()
    assert fh(B/'index.npz')==js(B/'index.json')['digest']
    idx=get_np(B/'index.npz')['head']
    receipt=js(B/'paths.json')
    assert receipt['lock']==fh('bridge-lock.json')
    prices=np.array(cfg['counts'])
    log=[];done={}
    for w in cfg['weights']:
        root=B/w
        if w+'p'not in receipt['paths']:break
        def read(t):
            u=root/(t+'.npz')
            assert fh(u.with_suffix('.json'))==receipt['paths'][w+t]
            assert fh(u)==js(u.with_suffix('.json'))['digest']
            return get_np(u)
        lesson=read('p')
        output={}
        for j,t in enumerate('ab'):
            m=read(t)
            for key,mask in variants(lesson['fragments'],int(w)):
                allow=(mask[:,None]&mask[None,:]).reshape(-1)
                sel=idx[:,j,allow].min(1,initial=2000000)
                sel[(sel==2000000)|m['fit']]=-1
                output[t+key]=sel
                log.append(dict(seed=w,n=(16,64)[j],strategy=key,templates=' '.join(map(str,np.flatnonzero(mask))),size=int(mask.sum()),slots=int(prices[allow].sum()),activated=int((~m['fit']).sum()),changed=int((sel>=0).sum())))
        done[w]=save_np(root/'decisions.npz',**output)
    print(put(B/'committed.json',dict(index=fh(B/'index.json'),models=fh(B/'paths.json'),programs=done,entries=table('bridge-actions',log))))
if __name__=='__main__':
    op=sys.argv[1]
    with job('bridge-'+op):{'index':catalog,'models':model,'submit':fix}[op]()
