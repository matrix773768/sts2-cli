"""Fixed 4499 steps. Keep last state, independent V7 reset for each size and initialization."""
from lab13b import *
from risk12 import *
from rp_learn12 import store_checkpoint,train_subset,read_best
from rp_predict12 import views
from rp_native12 import files,done,find
import check12 as prior
import gc
from collections import Counter
FIT13=JOB/'model/finished.json.gz'
ORDER=JOB/'training/ordered.json.gz'
def resolve(r):
    key=r['q']['id']
    u=prior.root(key) if r['source'] in ['old','dev'] else find(key)
    assert sig(u)==r['q']['digest']
    return u
def pack13(rows,device):
    items=[];truth=[]
    for i,r in enumerate(rows):
        if i%500==0:gate();gc.collect()
        q=r['q'];u=resolve(r)
        assert len(u['menus'])==1 and len(r['y'])==4*q['n']
        states=views(u,False)
        assert states==views(u,True)
        items.extend((s,q['enemy']) for s in states)
        truth.append(np.array(r['y']).reshape(4,-1).mean(-1))
    return make_set(items,truth,device)
def progress(net,data,count):
    truth=data[1][:count].cpu().numpy().astype(float)
    y=train_subset(net,data[0],count).astype(float)
    assert y.shape==truth.shape and np.isfinite(y).all()
    err=y-truth
    return dict(n=count,mse=float(np.mean(err**2)),rmse=float(np.mean(err**2)**.5),bias=float(err.mean()),
                loss=float(truth[np.arange(count),y.argmin(1)].mean()),rank=rank3(y,truth))
def pilot():
    t=time.perf_counter()
    device=init_device()
    assert device=='cuda'
    test_math()
    phase='PN'
    lock=fast(files(phase));b=fast(done(phase));rs=[]
    for q,v,h in zip(lock['questions'],b['audit'],b['refs'],strict=True):
        if 'partial' in v:continue
        a=fast(open_pin(h));assert a['t']['id']==q['id'] and len(a['rows'])==4
        rs.append(dict(q=q,y=[k['net'] for k in a['rows']],source='pilot'))
    data=pack13(rs,device)
    torch.manual_seed(91061)
    net=load(91061).to(device)
    opt=optimizer(net)
    draws=torch.tensor(stream(len(rs),640,120161),device=device)
    torch.cuda.synchronize()
    setup=time.perf_counter()-t
    intervals=[]
    for j,k in [(0,64),(64,352),(352,640)]:
        tick=time.perf_counter()
        for v in range(j,k):stat=update(net,opt,data,draws[v],True)
        assert torch.isfinite(stat).all()
        torch.cuda.synchronize()
        intervals.append((time.perf_counter()-tick)/(k-j))
    t=time.perf_counter()
    f=JOB/'pilot-gpu.pt'
    ref=store_checkpoint(f,net.state_dict())
    m=load(91061)
    m.load_state_dict(torch.load(open_pin(ref),map_location='cpu',weights_only=True))
    assert fingerprint9(net)==fingerprint9(m)
    x=progress(net,data,len(rs))
    assert torch.isfinite(torch.tensor(x['mse']))
    z=dict(device=device,peak=torch.cuda.max_memory_allocated(),cold=setup,steps=[64,288,288],
           seconds_per_step=intervals,reload=time.perf_counter()-t,model=ref,hash=fingerprint9(m),questions=len(rs))
    print(z,flush=True)
    put5(JOB/'pilot-gpu.json',z)
def fit(pack,val,count,seed,stamp):
    root=JOB/'model'/str(4*count)/str(seed)
    root.mkdir(parents=True,exist_ok=True)
    gate()
    torch.manual_seed(seed)
    net=load(seed).to('cuda')
    frozen={k:v.detach().clone() for k,v in net.state_dict().items() if k.split('.')[0] in CFG['freeze']}
    initial=fingerprint9(net)
    opt=optimizer(net)
    steps=4499
    order=stream(count,steps,CFG['draw'][RUNS.index(seed)])
    use=np.bincount(order.ravel(),minlength=count)
    assert order.size==143968 and len(use)==count and np.ptp(use)<=1 and use.min()>0
    h=sha256(order.tobytes()).hexdigest()
    meta=dict(seed=seed,menus=count,labels=count*4,steps=steps,stream=h,input=stamp,initial=initial,
              exposures=order.size,frequencies=dict(Counter(map(str,use))),distinct=int((use>0).sum())*4)
    f=root/'result.json.gz'
    if f.exists():
        entry=fast(f)
        assert entry['meta']==meta
        open_pin(entry['last'])
        return pin(f)
    six=min(steps,math.ceil(count*6/32))
    points=[round(i*steps/8) for i in range(9)]
    draws=torch.tensor(order,device='cuda')
    curve=[];previous=-1;middle=None;last=None
    saved=sorted(root.glob('commit-*.json'))
    if saved:
        state=read(saved[-1])
        assert state['meta']==orjson.loads(orjson.dumps(meta,option=orjson.OPT_NON_STR_KEYS))
        ck=torch.load(open_pin(state['ref']),map_location='cpu',weights_only=True)
        net.load_state_dict(ck['net']);opt.load_state_dict(ck['opt'])
        torch.set_rng_state(ck['cpu']);torch.cuda.set_rng_state(ck['cuda'])
        curve=state['curve'];previous=state['step'];middle=state['middle'];last=state['ref']
        assert fingerprint9(net)==state['hash']
    from replaygraph13 import Replay
    replay=Replay(net,opt,pack)
    resumed=max(previous,0)
    t=time.time()
    for step in sorted(set(points+[six])):
        if step<=previous:continue
        stats=[]
        for j in range(max(0,previous),step):
            if j%100==0:gate()
            stats.append(replay(draws[j],j-resumed))
        assert all(torch.equal(v,net.state_dict()[k]) for k,v in frozen.items())
        result=dict(step=step,six=step==six,regular=step in points,epochs=step*32/count,
               subset=progress(net,pack,min(1024,count)),dev=progress(net,val,len(val[1])),
               objective=torch.stack(stats).mean(0).tolist() if stats else [],elapsed=time.time()-t)
        curve.append(result)
        print('update',count,seed,step,round(result['elapsed'],2),flush=True)
        if step in [points[4],steps]:
            gate()
            out=root/f'state-{step}-{time.time_ns()}.pt'
            ref=store_checkpoint(out,dict(net=net.state_dict(),opt=opt.state_dict(),cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state()))
            if step==points[4]:middle=ref
            else:last=ref
            put5(root/f'commit-{step:06}.json',dict(step=step,meta=meta,ref=ref,middle=middle,hash=fingerprint9(net),curve=curve))
        previous=step
    assert previous==4499 and middle and last and len(curve)==len(set(points+[six]))
    return put5(f,dict(meta=meta,curve=curve,middle=middle,last=last,hash=fingerprint9(net)))
def train():
    rules=read(RULE)
    for k,h in rules['scripts'].items():assert sha(HERE/k)==h,k
    device=init_device()
    assert device=='cuda' and CFG==fast(OLD12/'model/information.json.gz')['training']
    gc.disable()
    z=fast(ORDER);t=time.time()
    assert z['eligible'] and len(z['items'])==max(z['sizes'])
    train=pack13(z['items'],device);val=pack13(z['dev'],device)
    gc.collect()
    stamp=pin(ORDER)
    print('encoded',time.time()-t,flush=True)
    runs=[fit(train,val,count,seed,stamp) for count in z['sizes'] for seed in RUNS]
    put5(FIT13,dict(runs=runs,order=stamp,cfg=CFG,peak=torch.cuda.max_memory_allocated(),end=now().isoformat()))
if __name__=='__main__':
    if sys.argv[1]=='pilot':pilot()
    else:train()
