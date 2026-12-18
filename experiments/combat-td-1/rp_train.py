"""The original ACT2-1 learner with frozen blocks of W and paired immutable draws."""
from night import *
os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
import adapt as a
import torch
from targets import returns,tests
from hashlib import sha256
from importlib.util import spec_from_file_location,module_from_spec
from rp_history import AUD
DIR=JOB/'training'
REG=X/'design/partition.json.gz'
def stable(path,value):
    if path.exists():
        assert obj(path)==orjson.loads(packed(value)),path
        return pin(path)
    return put(path,value)
def integers(data):
    k=0;chains=[];next_id=[];distance=[];keys=[]
    for ref in read(AUD/'bound.json')['parts']:
        for b in obj(open_pin(ref))['battles']:
            if b['room'] not in TIERS or not b['rows']:continue
            ids=b['rows'];start=k
            assert [v[3] for v in ids]==list(range(2,2+len(ids)))
            for step,h,checksum,turn in ids:
                seed,dev,fight,tier,H,Y,g,actual=map(int,data.meta[k])
                assert [seed,dev,tier,H,Y,actual]==[b['seed'],int(b['split']=='dev'),TIERS.index(b['room']),h,b['Y'],step]
                assert data.meta[start,2]==fight
                keys.append(checksum);k+=1
            assert start==0 or data.meta[start-1,2]!=fight
            next_id.extend([*range(start+1,k),-1]);distance.extend(reversed(range(k-start)))
            chains.append([start,k,fight,b['part'],b['ordinal'],b['step'],b['arm'],b['source']])
    assert k==len(data.meta)==13284
    # Independent packed feature checks, not just H/Y.
    tab=data.tables.cpu().numpy();row=data.rows.cpu().numpy()
    assert all(sha256(tab[x[x>0]].tobytes()).hexdigest()==v for x,v in zip(row,keys,strict=True))
    stable(DIR/'chains.json.gz',chains)
    return np.asarray(next_id),np.asarray(distance)
def setup():
    tests();fixed()
    assert torch.cuda.is_available()
    spec=spec_from_file_location('data1_value',REPO/'engine/CombatValue/train.py')
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    torch.set_num_threads(1)
    torch.set_float32_matmul_precision('highest')
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.manual_seed(SEEDS[0])
    return module
def weights(ref):
    return torch.load(open_pin(ref),map_location='cpu',weights_only=True)
def cold(module,source):
    model=module.Value(40).to('cuda')
    w=weights(source)
    if source==read(POLICY)['b40']:
        assert w['identity']['arm']=='B40' and w['identity']['updates']==98304
    model.load_state_dict(w['weights'],strict=True)
    return model.eval()
def dataset():
    data=a.Dataset(read(L1/'result.json'))
    train,dev=[np.flatnonzero(data.meta[:,1]==i) for i in range(2)]
    return data,train,dev
def check_grad(model,data,batch,target):
    args,mc=data.batch(batch)
    other=torch.as_tensor(target[batch],device='cuda',dtype=torch.float32)
    assert torch.equal(other,mc)
    ans=[]
    for truth in (mc,other):
        model.zero_grad(set_to_none=True)
        ((model(*args)-truth).square().mean()/64).backward()
        ans.append(torch.cat([p.grad.flatten() for p in model.parameters()]).detach())
    assert torch.allclose(*ans,rtol=.0001,atol=1e-5)
    return (ans[0]-ans[1]).abs().max().item()
def draws(data,seed):
    path=DIR/f'order-{seed}.npz'
    rng=np.random.default_rng(seed)
    ids=np.stack([data.take(rng) for _ in range(2560)])
    assert (data.meta[ids,1]==0).all() and (data.meta[ids[:,:80],3]==0).all() and (data.meta[ids[:,80:],3]==1).all()
    if path.exists():
        with np.load(path) as ar:assert np.array_equal(ids,ar['batches'])
    else:put_np(path,batches=ids)
    return ids,pin(path)
def boot():
    begun=time.perf_counter()
    module=setup()
    data,train,dev=dataset();nxt,dist=integers(data)
    model=cold(module,read(POLICY)['b40'])
    h,y=data.meta[:,4],data.meta[:,5]
    w=np.zeros(len(h));w[train]=a.predict(model,data,train)
    target=returns(h,y,nxt,w,1)
    assert np.array_equal(target,h-y)
    sequences=[draws(data,s) for s in SEEDS]
    diff=check_grad(model,data,sequences[0][0][0],target)
    initial=a.predict(model,data,dev)
    base=a.evaluate(model,data,dev,initial)
    lock=dict(init=read(POLICY)['b40'],inventory=pin(L1/'result.json'),history=pin(AUD/'bound.json'),worlds=pin(REG),
              updates=2560,period=256,arms={'P1-MC':1.,'P1-TD':.7},paired=[i[1] for i in sequences],seeds=SEEDS,
              use=[SEEDS[0]],selection='min(balanced_RMSE,step), positive 256 multiples only',
              policy='production only. No original confirmation dose locked',grad_lambda_one=diff,
              ntrain=len(train),ndev=len(dev),loss='H-G, MSE/64',device=torch.cuda.get_device_name(),
              torch=str(torch.__version__),TF32=False,seed_order='as ACT2-1',optimizer=['AdamW',.00035,.01,10],
              code={p.name:sha(p) for p in (HERE/'targets.py',HERE/'rp_train.py',A/'adapt.py',REPO/'engine/CombatValue/train.py')})
    design=stable(DIR/'lock.json',lock)
    if not (DIR/'baseline.npz').exists():put_np(DIR/'baseline.npz',meta=data.meta,nxt=nxt,dist=dist,train=train,dev=dev,vtrain=w[train],vdev=initial)
    print('loaded',len(train),len(dev),base['balanced_RMSE'],diff,time.perf_counter()-begun,flush=True)
    remap=np.full(len(h),-1);remap[train]=np.arange(len(train))
    valid=nxt[train]>=0;to=nxt[train].copy()
    to[valid]=remap[to[valid]];assert (to[valid]>=0).all()
    for role,lam in lock['arms'].items():
        gate()
        dest=DIR/role
        if (dest/'selected.json').exists():continue
        torch.manual_seed(SEEDS[0])
        model=cold(module,lock['init'])
        opt=torch.optim.AdamW(model.parameters(),lr=.00035,weight_decay=.01)
        curve=[]
        for start in range(0,2560,256):
            gate()
            end=start+256
            rp=dest/f'{end}.json'
            if rp.exists():
                prior=read(rp);ck=weights(prior['ckpt'])
                model.load_state_dict(ck['weights'],strict=True);opt.load_state_dict(ck['optimizer'])
                curve.append(prior);continue
            tick=time.perf_counter()
            model.eval()
            pred=a.predict(model,data,train) if lam<1 else w[train]
            assert np.isfinite(pred).all()
            loss=returns(h[train],y[train],to,pred,lam)
            assert np.array_equal(loss[~valid],target[train[~valid]])
            t=np.full(len(h),np.nan,np.float32);t[train]=loss
            frozen=put_np(dest/f'block-{start}-{time.time_ns()}.npz',loss=t[train],w=pred if lam<1 else np.array([]))
            target_gpu=torch.as_tensor(t,device='cuda')
            model.train();vec=[]
            for ids in sequences[0][0][start:end]:
                args,truth=data.batch(ids)
                opt.zero_grad(set_to_none=True)
                z=(model(*args)-target_gpu[torch.as_tensor(ids,device='cuda')]).square().mean()/64
                z.backward()
                grad=torch.nn.utils.clip_grad_norm_(model.parameters(),10,error_if_nonfinite=True)
                opt.step();vec.append(torch.stack((z.detach(),grad.detach())))
            stats=torch.stack(vec).cpu().numpy();assert np.isfinite(stats).all()
            model.eval()
            v=a.predict(model,data,dev);assert np.isfinite(v).all()
            metrics=a.evaluate(model,data,dev,v)
            payload=dict(weights=model.state_dict(),optimizer=opt.state_dict(),identity=dict(model=role,updates=end,seed=SEEDS[0],lock=design))
            blob=io.BytesIO();torch.save(payload,blob)
            ckpt=atomic(dest/f'checkpoint-{end}-{time.time_ns()}.pt',blob.getvalue())
            devref=put_np(dest/f'dev-{end}-{time.time_ns()}.npz',values=v)
            row=dict(model=role,step=end,dev=metrics,ckpt=ckpt,values=devref,block=frozen,
                     clipped=float((stats[:,1]>10).mean()),scaled_loss=float(stats[:,0].mean()),
                     different=int(np.count_nonzero(t[train]!=target[train])),
                     wall=time.perf_counter()-tick,peak=torch.cuda.max_memory_allocated())
            curve.append(row);put(rp,row)
            print(role,end,round(metrics['balanced_RMSE'],5),round(row['wall'],2),free(),flush=True)
        best=min(curve,key=lambda x:(x['dev']['balanced_RMSE'],x['step']))
        put(dest/'selected.json',dict(best=best,lock=design,rows=[pin(dest/f'{r["step"]}.json') for r in curve]))
    print('elapsed',time.perf_counter()-begun,flush=True)
if __name__=='__main__':boot()
