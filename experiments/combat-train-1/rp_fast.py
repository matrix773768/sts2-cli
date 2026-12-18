from pools import *
from targets import returns
from time import perf_counter as clock
def grad(m,args,truth):
    m.zero_grad(set_to_none=True)
    val=m(*args)
    z=(val-truth).square().mean()/64;z.backward()
    return val.detach().cpu().numpy(),torch.cat([x.grad.flatten() for x in m.parameters()]).cpu().numpy()
def delta(a,b):
    diff=np.subtract(a,b,dtype=float)
    return [float(abs(diff).max()),float(np.mean(diff**2)**.5)]
def trial():
    guard();setup()
    dest=R/'pilot'/f'fast{time.time_ns()}';dest.mkdir(parents=True)
    start=clock()
    d=Data();global_ids=order(d.v,26121819,512)
    draw=d.local[global_ids]
    initial={};meta={};fwd={};proof={};batches=[]
    z=d.all[d.dev];print('mapped',clock()-start,torch.cuda.get_device_name(),flush=True)
    for width in ('W40','W160'):
        m,meta[width]=init(width)
        initial[width]=save_torch(dest/(width+'.pt'),dict(weights=m.state_dict(),width=width,hash=tensors(m)))
        m=efficient(m.cuda());fwd[width],result=predict(d,m)
        if width=='W40':assert abs(result['balanced']-20.50113746)<.001
        other=d.infer(m,d.dev,371)
        x=delta(fwd[width],other);assert x[0]<=.001 and x[1]<=.0001
        proof[width]=dict(metric=result,batch_difference=x)
        # Each step is compared with the unmodified reader on exactly the same 160 ids.
        lam1=ret.plan(d.pool,draw[:12].ravel())
        alt=ret.compute(d.pool,lam1,np.zeros(len(lam1.predict)),1).astype('f4').reshape(12,-1)
        orig=wide.architecture(width).cuda()
        orig.load_state_dict(m.state_dict())
        for i in range(12):
            args,y=d.v.torch_batch(global_ids[i],'cuda')
            live=d.batch(draw[i])
            assert torch.equal(args[0][args[1].long()],live[0][live[1].long()]) and args[2]==live[2]
            assert np.array_equal(y.cpu().numpy(),alt[i])
            out,gs=grad(orig,args,y)
            out2,gs2=grad(m,live,torch.as_tensor(alt[i],device='cuda'))
            ei,eg=delta(out,out2),delta(gs,gs2)
            assert ei[0]<.0005 and eg[0]<.0005
            batches.append(dict(width=width,index=i,output=ei,grad=eg,rows=digest(global_ids[i])))
        print('max abs grad',max(z['grad'][0] for z in batches),flush=True)
        print(width,result,clock()-start,flush=True)
    a64={};cpu={};fp32={}
    for width in ('W40','W160'):
        m,_=init(width,torch.float64);b,_=init(width)
        a64[width]=[];cpu[width]=[]
        with torch.no_grad():
            for i in range(12):
                (table0,rows,k),_=d.v.torch_batch(global_ids[i])
                a64[width].append(m(table0.double(),rows,k).numpy())
                cpu[width].append(b(table0,rows,k).numpy())
        fp32[width]=delta(np.array(cpu[width]).ravel(),d.all['h'][draw[:12].ravel()]-d.infer(b.cuda(),draw[:12].ravel()))
        assert fp32[width][0]<=.001 and fp32[width][1]<=.0001
    fp64=delta(*a64.values());cpu_diff=delta(*cpu.values());gpu_diff=delta(*fwd.values())
    assert fp64[0]<=1e-9 and all(x[0]<=.001 and x[1]<=.0001 for x in (cpu_diff,gpu_diff))
    print('init',fp64,cpu_diff,gpu_diff,flush=True)
    runs={};startblocks=clock()
    for arm in ARMS:
        guard();torch.cuda.reset_peak_memory_stats()
        width=arm.split('-')[0]
        m=wide.architecture(width);m.load_state_dict(load_torch(initial[width])['weights'],strict=True)
        efficient(m.cuda());opt=optimizer(m)
        torch.cuda.synchronize()
        t=clock()
        loss,w,ix=d.target(m,arm,draw[:256])
        target=clock()-t
        if w is not None:
            full=np.zeros(d.n);full[ix]=w
            for lam in (0.,.70,1.):
                truth=returns(d.h,d.y,d.next,full,lam)
                work=ret.plan(d.pool,draw[:256].ravel())
                ref=ret.compute(d.pool,work,full[work.predict],lam)
                assert np.max(abs(truth[work.rows]-ref))<1e-10
                if lam==.7:assert np.array_equal(loss.ravel(),ref.astype('f4'))
        t=clock();stats=update(d,m,opt,draw[:256],loss,schedule(4096)[:256]);seconds=clock()-t
        gap=spread(m)
        if width=='W160':assert gap>0
        t=clock();yh,metrics=predict(d,m);evaluate=clock()-t
        t=clock();ck=save_torch(dest/f'{arm}.pt',dict(weights=m.state_dict(),opt=opt.state_dict(),step=256,width=width))
        pred=put_np(dest/f'{arm}.npz',prediction=yh);write=clock()-t
        t=clock();x=load_torch(ck)
        clone=wide.architecture(width);clone.load_state_dict(x['weights']);efficient(clone.cuda())
        observed,_=predict(d,clone);cold=clock()-t
        assert np.allclose(observed,yh,atol=.0001,rtol=0)
        runs[arm]=dict(target=target,update=seconds,dev=evaluate,save=write,cold=cold,pred=pred,ckpt=ck,spread=gap,
                    peak=torch.cuda.max_memory_allocated(),metric=metrics,mean_loss=stats[:,0].mean(),
                    refresh=0 if w is None else len(w))
        print(arm,round(target,3),round(seconds,3),round(evaluate,3),round(write,3),round(cold,3),gap,flush=True)
        if arm=='W160-TD':
            # Compare the entire next block after optimizer reload against uninterrupted updates.
            altopt=optimizer(clone);altopt.load_state_dict(x['opt'])
            check=[]
            for net,adam in ((m,opt),(clone,altopt)):
                y,_,_=d.target(net,arm,draw[256:])
                out=update(d,net,adam,draw[256:],y,schedule(4096)[256:512])
                check.append([digest(y),digest(out),tensors(net)])
            assert check[0]==check[1],check
    print(put(dest/'report.json',dict(runs=runs,initial=initial,meta=meta,batches=batches,proof=proof,device=torch.cuda.get_device_name(),
          cpu_gpu=fp32,fp64=fp64,cpu=cpu_diff,gpu=gpu_diff,reload=check,duration=clock()-start,at=stamp(),code=code())),flush=True)
if __name__=='__main__':trial()
