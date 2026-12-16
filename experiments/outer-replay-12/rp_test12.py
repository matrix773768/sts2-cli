"""Finite differences in the analytic loss, tiny historical fit, shuffled supervision, receipt exercise."""
from domain12 import *
from rp_native12 import done,files,fast,open_pin,find,MOVES,put5,initializer,audit
from risk12 import *
import io
def tiny(phase):
    t=time.time()
    d=fast(done(phase))
    x=fast(open_pin(d['lock']))
    items=[];labels=[];refs=[]
    for q,r,v in zip(x['questions'],d['refs'],d['audit'],strict=True):
        if 'partial' in v:continue
        b=fast(open_pin(r))
        assert b['t']['moves']==MOVES and q['n']==1 and sig(b['t'])==v['task']
        z=find(q['id'])
        assert q['digest']==sig(z)
        items.extend((view(z,p),q['enemy']) for p in MOVES)
        labels.append([t['net'] for t in b['rows']])
        refs.append(r)
    print('loaded',phase,len(labels),time.time()-t,flush=True)
    return items,labels,refs
def exercise():
    dev=init_device()
    test_math()
    seed=RUNS[0]
    torch.manual_seed(seed)
    start=time.time()
    x,y,refs=tiny('PO')
    h,k,_=tiny('PN')
    init=catalog()
    data=make_set(x[:128],y[:32],dev)
    val=make_set(h,k,dev)
    timings=dict(load=time.time()-start)
    source=load(seed)
    base=fingerprint9(source)
    output=[]
    order=np.random.default_rng(120038).permutation(32)
    rows=torch.arange(32,device=dev)
    initial=pred(source.to(dev),data[0]).reshape(-1,4)
    for shuffle in (False,True):
        gate()
        torch.manual_seed(seed)
        net=load(seed).to(dev)
        assert fingerprint9(net)==base
        opt=optimizer(net)
        train=(data[0],data[1][order],data[2]) if shuffle else data
        tick=time.time()
        logs=[];stats=[]
        for i in range(385):
            if i in (0,32,128,256,384):
                gate()
                fit=pred(net,data[0]).reshape(-1,4)
                stats.append(dict(update=i,**metrics(fit,np.array(y[:32]),initial.argmin(1))))
                if i==384:break
            g=update(net,opt,train,rows,True)
            if i==0:
                layers={k:float(p.grad.norm().item()) for k,p in net.named_parameters() if p.grad is not None}
                for k in ('ids.weight','entity.0.weight','encounter.0.weight','condition.weight','loss.weight','death.weight'):
                    assert layers[k]>0,k
                assert net.dispersion.weight.grad is None and net.progress.weight.grad is None
                tick=time.time()
            logs.append(g)
        grad=torch.stack(logs).cpu().numpy()
        assert np.isfinite(grad).all()
        wall=time.time()-tick
        a=time.time()
        sample=pred(net,val[0])
        sweep=time.time()-a
        state=io.BytesIO()
        torch.save(dict(net=net.state_dict(),optimizer=opt.state_dict()),state)
        restored=load(seed).to(dev)
        opt2=optimizer(restored)
        old=torch.load(io.BytesIO(state.getvalue()),map_location=dev,weights_only=True)
        restored.load_state_dict(old['net'])
        opt2.load_state_dict(old['optimizer'])
        assert np.array_equal(sample,pred(restored,val[0]))
        for m,o in [(net,opt),(restored,opt2)]:update(m,o,train,rows,True)
        assert fingerprint9(net)==fingerprint9(restored)
        print('permutation',shuffle,'seconds',wall,'RMSE',stats[0]['rmse'],stats[-1]['rmse'],flush=True)
        output.append(dict(shuffle=shuffle,curve=stats,gradients=layers,sweep=sweep,sweep_n=len(k),seconds=wall,steps=383,
            grad=float(grad[:,3].mean()),peak=torch.cuda.max_memory_allocated() if dev=='cuda' else None,checkpoint=state.tell()))
    assert output[0]['curve'][-1]['rmse']<output[0]['curve'][0]['rmse']
    initializer()
    t=time.time()
    assert all('partial' not in audit.verify_one(ref) for ref in refs)
    timings.update(raw_recheck=time.time()-t,recheck_n=len(refs),total=time.time()-start)
    print(timings,flush=True)
    put5(JOB/'design/tiny.json',dict(scales=init[1],pilot=pin(done('PO')),device=dev,torch=torch.__version__,
        config=CFG,initial=base,rows=output,timings=timings,permutation=order.tolist(),exact_resume=True))
if __name__=='__main__':exercise()
