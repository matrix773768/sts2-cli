"""Rebuild the tune menus with the pinned independent executable and compare
the actual Rust price, candidate order and charged bill with the Torch file."""
from quality4 import *
from series4 import *
from allocate4 import labels,read_arm
def training():
    cfg=design()
    hashes={};weight=[];sets={}
    for k in SEEDS:
        initial=set()
        base=get(f'B4{k}/model.json')
        same=get(f'Focus{k}/model.json')
        for arm in STUDENTS:
            name=arm+k
            meta=get(f'{name}/model.json')
            digest1=verify_weight(name)
            assert meta['seed']==SEEDS[k] and meta['steps']==3000 and meta['chain']==k and meta['arm']==arm
            assert meta['design']==pin(OUT/'design.json') and meta['code']==pin(HOME/'learn4.py')
            assert meta['fit']==pin(OUT/f'fit/{arm}.json')
            assert meta['sha']==digest1
            initial.add(meta['init'])
            z=get('fit/'+arm+'.json')
            if arm in ['Rand','Focus','Raw','Same']:assert meta['log'][:2]==base['log'][:2]
            if arm in ['Raw','Same']:
                assert z['ids']==get('fit/Focus.json')['ids'] and z['masks']==get('fit/Focus.json')['masks']
                assert meta['log'][-1]['batch']==same['log'][-1]['batch']
            if arm in sets:assert sets[arm]==meta['fit']
            sets[arm]=meta['fit']
            hashes[name]=digest1
            weight.append(dict(name=name,sha256=digest1,size=model(name).stat().st_size,seed=SEEDS[k],menus=z['menus'],rows=z['rows'],
                        labels_sha=z['targets'],negative=z['negative'],masked=len(z['masks']),vram=meta['vram'],loss=meta['log'][-1]['loss'],
                        cpu=meta['clock']['cpu']/1e9,wall=meta['clock']['wall']/1e9,init=meta['init'],prefix=meta['log'][1]['state'],
                        batches=meta['log'][-1]['batch']))
        assert len(initial)==1
    assert len(set(hashes.values()))==len(hashes)==30
    table('WEIGHTS.csv',weight)
    save('review/training.json',dict(chains=len(SEEDS),weights=hashes,spec=pin(OUT/'design.json')))
def parity():
    import model1 as m
    m.torch.set_num_threads(2)
    ms,vs,(_,dev),r=data()
    refs=references(ms,dev)
    rows=defaultdict(dict)
    for mid in refs:
        z=ms[mid]
        rows[z['i']][z['j']]=mid
    parity=[];scores=[];details=[];memo={}
    qa=features()
    for a in MAIN[1:]:
        path=model(a).with_name('C.pt')
        net=m.restore(path)
        bids=[];indices=[];obs=[]
        with service(Z3/'reader',a) as h:
            for i,task in rows.items():
                _,salt,seq=vs[i]
                args=[v for k in seq for v in [k,0]]
                z=send(h,'bank',r[i],salt,1,0,len(seq),*args)
                for j,mid in task.items():
                    assert z['K'][j][1]==ms[mid]['code']
                    menu=[f for f in z['V'] if f[0]==j]
                    pred=[]
                    for k,(_,ii,w,l,fee,key,won,bill) in enumerate(menu):
                        q,word,length,f=ms[mid]['f'][k]
                        assert (k,word,length,f,q<0)==(ii,w,l,fee,bool(won)) and bill>=0
                        pred.append(fee+bill/1000)
                        if q>=0:
                            bids.append(bill/1000)
                            indices.append(q)
                    assert len(pred)==len(ms[mid]['f']) and np.argmin(pred)==z['K'][j][3]
                    ref=refs[mid]
                    if a=='G1':assert np.allclose(pred,ref['g'],rtol=0,atol=1e-8)
                    assert np.isfinite(ref['search']).all()
                    v=measure(ms,mid,pred,ref['search'])
                    obs.append(v)
                    if a in ['Focusa','G1','B8a','Randa','Samea']:
                        details.append(dict(mid=mid,model=a,choice=int(np.argmin(pred)),best_ix=int(np.argmin(ref['search'])),**v))
                    memo.setdefault(a,{})[mid]=pred
        with m.torch.no_grad():
            netval=net(m.torch.tensor(qa[indices,16:])).clamp_min(0).numpy()
        error=abs(netval-np.array(bids))
        assert error.max()<.002,(a,error.max())
        parity.append(dict(model=a,menus=len(refs),rows=len(indices),max_abs=error.max(),wire=verify_weight(a),teacher=pin(path)))
        scores.append(dict(model=a,**aggregate(obs)))
        print(a,len(obs),error.max(),scores[-1]['regret'],scores[-1]['over5'],flush=True)
    for arm in STUDENTS:
        obs=[measure(ms,mid,memo[arm+k][mid],r['search']) for mid,r in refs.items() for k in SEEDS]
        scores.append(dict(model=arm,**aggregate(obs)))
    save('review/tune.gz',memo)
    table('PARITY.csv',parity);table('QUALITY.csv',scores);table('TUNE_CASES.csv',details)
def prices():
    rows=[];ops=[]
    for label in sorted((OUT/'labels').iterdir()):
        c=costs(label.name);spec=get(label/'spec.gz')
        ops.append(dict(label=label.name,menus=c['menus'],rows=c.get('targets',0),cpu=c['cpu'],wall=c['wall'],ms=c['ms'],outer=spec['requests'][0][2],
                        student=c['cfg'][0],inner_n=c['cfg'][1],width=c['cfg'][2],depth=c['cfg'][3],paired=c['pair'],calls=c['calls'],
                        votes=c.get('draws',0),asks=c.get('asks',0),hits=c.get('hits',0),search=c.get('choices',0),trials=c.get('inner',0),cuts=c.get('cuts',0),masked=c.get('masked',0),
                        exact=c.get('exact',0),cap=c['exact_cap'],bytes=sum(f.stat().st_size for f in label.iterdir())))
    for v in ['B4','B8','B16','B32','B64','Only','Rand','Focus']:
        z=read_arm(v)
        parts=[costs(a) for a in labels(v)]
        common=([costs(a) for a in labels('B4')]+[costs('prices')]) if z['shared'] else []
        scout=get('scout.json') if common else dict(cpu=0,wall=0)
        assert z['cpu']==sum(a['cpu'] for a in common+parts)+scout['cpu']/1e9
        assert z['menus']==sum(a['menus'] for a in parts)
        rows.append(dict(policy=v,menus=z['menus'],n=z['n'],rows=sum(c.get('targets',0) for c in parts),
            outer=sum(c.get('draws',0) for c in parts),inner=sum(c.get('inner',0) for c in parts),hits=sum(c.get('hits',0) for c in parts),
            cuts=sum(c.get('cuts',0) for c in parts),masked=sum(c.get('masked',0) for c in parts),cpu=z['cpu'],base_cpu=z['shared'],
            extra_cpu=z['cpu']-z['shared'],wall=sum(c['wall'] for c in common+parts)+scout['wall']/1e9,
            ratio=z['cpu']/read_arm('B8')['cpu']))
    table('COSTS.csv',rows);table('COLLECTION.csv',ops)
if __name__=='__main__':
    for name in sys.argv[1:]:globals()[name]()
