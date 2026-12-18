"""Rebuild each checkpoint from disk and recompute the historical score and block targets."""
from rp_train import *
def verify():
    module=setup();data,train,dev=dataset()
    lock=read(DIR/'lock.json')
    assert lock['code']['rp_train.py']==sha(HERE/'rp_train.py') and lock['worlds']==pin(REG)
    nxt,distance=integers(data)
    reindex={int(j):i for i,j in enumerate(train)}
    next_id=np.asarray([reindex[k] if k>=0 else -1 for k in nxt[train]])
    with np.load(open_pin(lock['paired'][0])) as z:
        order=z['batches'];assert (data.meta[order,1]==0).all()
        assert np.array_equal(order,np.stack([data.take(rng) for rng in [np.random.default_rng(SEEDS[0])] for _ in range(2560)]))
    baseline=cold(module,lock['init'])
    p=a.predict(baseline,data,dev)
    refs={};models={}
    for r,lam in lock['arms'].items():
        src=DIR/r/'selected.json';rows=[read(open_pin(v)) for v in read(src)['rows']]
        prior=baseline;delta=[];cal=[]
        for block,row in enumerate(rows):
            assert row['model']==r and row['step']==256*(block+1)
            ident=weights(row['ckpt'])['identity']
            assert ident==dict(model=r,seed=SEEDS[0],updates=row['step'],lock=pin(DIR/'lock.json'))
            m=cold(module,row['ckpt'])
            pred=a.predict(m,data,dev)
            with np.load(open_pin(row['values'])) as f:
                delta.append(float(np.abs(pred-f['values']).max()))
            assert delta[-1]<1.e-4
            metric=a.evaluate(m,data,dev,pred)['balanced_RMSE']
            assert abs(metric-row['dev']['balanced_RMSE'])<1.e-5
            cal.append((metric,row['step']))
            H=data.meta[train,4];Y=data.meta[train,5]
            base=a.predict(prior,data,train) if lam<1 else np.zeros_like(H)
            # Closed-form expansion with terminal coefficient lambda**distance.
            g=(lam**distance[train])*Y
            if lam<1:
                for lag in range(1,int(distance[train].max())+1):
                    ix=np.flatnonzero(distance[train]>=lag)
                    g[ix]+=(1-lam)*(lam**(lag-1))*base[ix+lag]
            with np.load(open_pin(row['block'])) as f:
                assert np.allclose(H-g,f['loss'],atol=2.e-5,rtol=0.)
                if lam<1:assert np.allclose(base,f['w'],atol=1.e-4,rtol=0.)
            prior=m
        assert len(cal)==10
        best=min(cal);v=read(src)['best']
        assert v['step']==best[1] and v==rows[best[1]//256-1]
        refs[r]=dict(ckpt=v['ckpt'],step=v['step'],balanced=best[0],maximum_error=max(delta),selection=pin(src))
        print(r,refs[r],flush=True)
    output=dict(models=refs,baseline=a.evaluate(baseline,data,dev,p),plan=pin(DIR/'lock.json'),data=pin(AUD/'bound.json'))
    return stable(DIR/'cold.json',output)
if __name__=='__main__':print(verify())
