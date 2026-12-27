"""Rebuild the tune menus with the pinned independent executable and compare
the actual Rust price, candidate order and charged bill with the Torch file."""
from quality4 import *
from series4 import *
from allocate4 import labels,read_arm
MAIN=['mu','G1','G3a']+[a+k for a in ['B4','B8','Focus','Same'] for k in ('ab' if a=='Same' else 'abc')]
STUDENTS=['B4','B8','Focus']
def training():
    result=[]
    for name in MAIN[3:]:
        arm,k=name[:-1],name[-1]
        m=get(f'{name}/model.json')
        assert m['seed']==SEEDS[k] and m['steps']==3000 and m['code']==pin(HOME/'learn4.py')
        assert m['design']==pin(OUT/'design.json') and m['fit']==pin(OUT/f'fit/{arm}.json')
        base=get(f'B4{k}/model.json')
        assert m['init']==base['init']
        if arm in ('Focus','Same'):assert m['log'][:2]==base['log'][:2]
        if arm=='Same':assert m['log'][-1]['batch']==get(f'Focus{k}/model.json')['log'][-1]['batch']
        result.append(dict(name=name,sha256=verify_weight(name),seed=SEEDS[k],steps=m['steps'],cpu=m['clock']['cpu']/1e9,wall=m['clock']['wall']/1e9,
                      init=m['init'],prefix=m['log'][1]['state'],batches=m['log'][2]['batch']))
    assert len(result)==11
    table('WEIGHTS.csv',result)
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
                    if a in ['Focusa','G1','B8a','Samea']:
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
if __name__=='__main__':training();parity()
