"""Engineering tests use no historical evaluation worlds or checkpoint comparisons by performance."""
from trajectory14 import *
from reference import rp14_metrics as ref
def pilot():
    safe()
    t0=time.perf_counter()
    assert r.init_device()=='cuda'
    r.test_math()
    for i in range(1,4500):
        assert abs(factor(i,True)-ref.lr_factor(i,True))<1e-14 and factor(i,False)==1.
    for bad in [0,4500]:
        try:factor(bad,False)
        except ValueError:continue
        raise AssertionError
    assert BETA==ref.BETA and abs(BETA**128-.5)<1e-13
    full,dev=cached('train','cuda'),cached('dev','cuda')
    seed=r.RUNS[0]
    ix,meta=stream14('full',seed)
    order=torch.tensor(ix,device='cuda')
    subset=torch.arange(1024,device='cuda')
    model=Engine(seed,full,order,False)
    assert model.frozen and not list(model.net.named_buffers())
    model.observe(subset,dev)
    pre=time.perf_counter()
    cost=[];mon=[];saves=[];loads=[]
    def checked():
        ema=model.ema_params[0].clone()
        result,lr=model.advance()
        assert torch.isfinite(result).all()
        expected=ema.double()*BETA+model.net_params[0].double()*(1.-BETA)
        torch.testing.assert_close(model.ema_params[0].double(),expected,atol=3e-7,rtol=2e-6)
        return result
    m=JOB/'pilot'
    start_step=0
    for last in [8,9,16,562,1125,1687,2250]:
        stats=[]
        t=time.perf_counter()
        for i in range(model.t,last):
            if i%128==0:safe()
            if i<16:stats.append(checked())
            else:stats.append(model.advance()[0])
        assert torch.isfinite(torch.stack(stats)).all()
        span=time.perf_counter()-t
        cost.append([last,span,span/(last-start_step)])
        start_step=last
        print(last,span,flush=True)
        if last in (8,9,16):
            boundary=copy.deepcopy(model.net.state_dict())
            torch.manual_seed(seed)
            other=r.load(seed).to('cuda')
            opt=r.optimizer(other)
            for j in range(last):r.update(other,opt,full,order[j],True)
            assert equal_tree(other.state_dict(),boundary) and equal_tree(opt.state_dict(),model.opt.state_dict())
            del other,opt,boundary
        if last in POINTS:
            t=time.perf_counter()
            model.verify()
            views=model.observe(subset,dev)
            mon.append(time.perf_counter()-t)
            f=m/f'pilot-{last}.pt'
            t=time.perf_counter()
            saved=write_state(f,model.snapshot(meta,last==MID))
            saves.append(time.perf_counter()-t)
            t=time.perf_counter()
            cold=torch.load(f,map_location='cpu',weights_only=True)
            for k,net in [('net',model.net),('ema',model.ema)]:
                assert equal_tree(cold[k],net.state_dict())
            loads.append(time.perf_counter()-t)
    identity=old_check(model,23992,seed)
    assert torch.equal(cold['stream'],order.cpu())
    model.decay=True
    for j in range(16):
        _,lr=model.advance()
        assert lr==[b*factor(MID+j+1,True) for b in model.rate] and lr[0]<CFG['encoder']
    expected=model.snapshot(meta,True)
    replica=Engine(seed,full,order,True)
    replica.restore(cold,meta)
    assert replica.t==MID
    for _ in range(16):replica.advance()
    assert equal_tree(expected,replica.snapshot(meta,True))
    replica.verify()
    elapsed_time=time.perf_counter()-t0
    result=dict(step=cost,observe=mon,save=saves,load=loads,cold=pre-t0,total=elapsed_time,peak=torch.cuda.max_memory_allocated(),
        optimizer_identity=identity,hash=saved,reference_eager=[8,9,16],resumed=[2250,2266],decay_at=[factor(t,True) for t in (2250,2251,4499)],
        buffers=list(dict(model.net.named_buffers())),trainable=len(model.net_params),frozen=list(model.frozen),
        torch=str(torch.__version__),cuda=str(torch.version.cuda),gpu=torch.cuda.get_device_name())
    emit('pilot.json',result)
    print('pilot pass',identity,elapsed_time,result['peak'],flush=True)
if __name__=='__main__':pilot()
