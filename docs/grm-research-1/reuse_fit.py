"""Frozen specialists, LR-only control, and training-state soft selection. No access to layout or scoring."""
from reuse_design import *
from five_fit import starter,write,read,inv,seed_all,torch,math
from torch import nn
def box(s):return U/str(s)
def restore(s,key):
    if key=='old':return inv.load('extend',s,32768).eval()
    z=f.Y/f'wide-{s}'if key=='new'else box(s)/'slow'
    file=z/'4096.pt'
    assert fh(file)==js(z/'4096.json')['sha']
    net=inv.Peel().cuda()
    net.load_state_dict(torch.load(file,map_location='cuda',weights_only=True)['net'])
    return net.eval()
def slow(s):
    z=box(s)/'slow'
    parent=f.Y/f'wide-{s}'
    assert fh(parent/'4096.pt')==js(parent/'4096.json')['sha']
    if (z/'done.json').exists():return
    anchor=js('five-lock.json');ids=tuple(anchor['order'][4][2])
    step=max([int(p.stem)for p in z.glob('*.pt')if p.with_suffix('.json').exists()]+[0])
    if not step:
        net,opt,rng=starter('wide',s)
        write(z,net,opt,rng,0,dict(step=0,source=fh('reuse-lock.json')))
    else:net,opt,rng=read(z,s,'wide',step)
    while step<4096:
        net.train();batchinfo=[];start=time.perf_counter()
        for i in range(step,step+256):
            n,data=f.draw(rng,'wide',ids)
            batch=tuple(torch.as_tensor(u,device='cuda')for u in data)
            opt.param_groups[0]['lr']=(.00008+.0007*(1+math.cos(math.pi*i/4095)))/20
            batchinfo.append(inv.update(net,opt,batch))
        loss,accuracy=torch.stack(batchinfo).mean(0).tolist()
        assert 0<=loss<30
        step+=256
        meta=dict(step=step,loss=loss,accuracy=accuracy,seconds=time.perf_counter()-start,memory=torch.cuda.max_memory_allocated(),health=safety())
        write(z,net,opt,rng,step,meta)
        if (parent/f'{step}.json').exists():assert js(z/f'{step}.json')['rng']==js(parent/f'{step}.json')['rng']
        state('selector','slow',f'seed {s} step {step} complete',math.ceil(meta['seconds']*(4096-step)/256))
        guard()
    put(z/'done.json',dict(source=fh('reuse-lock.json'),s=s,sha=fh(z/'4096.pt'),parent=fh(parent/'identity.json')))
def gate_features(lo,hi,used,allowed,p,q):
    def stats(p):
        t=torch.topk(p,2,dim=1).values
        return t[:,0],t[:,1],-(p*p.clamp_min(1e-28).log()).sum(1)/6.2
    x=lo.float();y=hi.float()
    pos=torch.arange(8,device=p.device)
    return torch.stack([x.log1p().mean(1)/6,x.log1p().amax(1)/8,y.clamp_max(100000.).log1p().mean(1)/7,(x==0).float().mean(1),(x==y).float().mean(1),(y>=100000.).float().mean(1),((used[:,None]>>pos)&1).float().sum(1)/6,allowed.float().mean(1),
       *stats(p),*stats(q),(p-q).abs().sum(1)/2,(p.argmax(1)==q.argmax(1)).float(),(p*q).sum(1)],1)
def make_gate():
    return nn.Sequential(nn.Linear(17,32),nn.Tanh(),nn.Linear(32,1))
def features(a,b,z):
    x,lo,hi,use,truth=[torch.as_tensor(t,device='cuda')for t in z]
    left,v,free,l,h,valid=a.rank(x,lo,hi,use)
    right=b.order(v,lo,hi,l,h,valid).masked_fill(~valid,-1.e7)
    p=left.softmax(1);q=right.softmax(1)
    inp=gate_features(lo,hi,use,valid,p,q)
    row=torch.arange(len(p),device='cuda')
    return torch.column_stack([inp,p[row,truth],q[row,truth],valid[row,truth].float()])
def evidence(s,a,b):
    r=np.random.default_rng(s+190207);recent=f.streams(s)
    ids=tuple(js('five-lock.json')['order'][4][2])
    table=[];digest=hashlib.sha256()
    with torch.no_grad():
        for i in range(512):
            n=[4,8,16,16,32][int(r.integers(5))]
            before=f.synth(r,48,n,5,'extend',False)
            _,after=f.draw(recent,'wide',ids)
            for packet in [before,after]:
                for value in packet:digest.update(value.tobytes())
                table.append(features(a,b,packet))
            if i%128==127:guard()
        m=torch.cat(table).cpu()
    assert r.bit_generator.state==js(D/f'inverse-fit/extend/{s}/512.json')['rng']and [k.bit_generator.state for k in recent]==js(f.Y/f'wide-{s}/512.json')['rng']
    assert torch.isfinite(m).all()and m.shape==(49152,20)and (m[:,-1]==1).all()
    return m[:,:19],digest.hexdigest()
def fit_router(s):
    home=box(s)
    if (home/'tuned.json').exists():return
    seed_all(s+22278);r=np.random.default_rng(s+724821)
    a=restore(s,'old');b=restore(s,'new')
    time0=time.perf_counter()
    data,digest=evidence(s,a,b)
    sample=save_np(home/'gate-input.npz',evidence=data.numpy())
    data_time=time.perf_counter()-time0
    control=make_gate()
    prior=nn.Parameter(torch.zeros(()))
    opt=torch.optim.AdamW([prior,*control.parameters()],lr=.005)
    idx=r.integers(0,len(data),(512,512))
    history=[]
    for it,sub in enumerate(idx):
        v=data[sub];labels=v[:,17:19]
        weight=torch.sigmoid(control(v[:,:17])).flatten()
        def objective(w):return -torch.log(((1-w)*labels[:,0]+w*labels[:,1]).clamp_min(1e-30)).mean()
        loss=objective(weight);base=objective(prior.sigmoid())
        opt.zero_grad(set_to_none=True)
        (loss+base).backward()
        opt.step()
        if it%32==31:history.append([it+1,loss.item(),base.item(),prior.sigmoid().item(),weight.mean().item()])
    params={k:v.detach().numpy()for k,v in control.state_dict().items()}
    params['prior']=np.array(prior.sigmoid().item(),np.float32)
    h=save_np(home/'router.npz',**params)
    print(now(),s,'gate',history[-1],flush=True)
    put(home/'tuned.json',dict(checksum=digest,examples=sample,parameters=h,source=fh('reuse-lock.json'),curve=history,table_s=data_time,total_s=time.perf_counter()-time0))
def restore_control(s):
    home=box(s);meta=js(home/'tuned.json')
    assert fh(home/'router.npz')==meta['parameters'] and fh(home/'gate-input.npz')==meta['examples']
    params=get_np(home/'router.npz')
    c=make_gate();prior=float(params.pop('prior'))
    c.load_state_dict({k:torch.as_tensor(v)for k,v in params.items()})
    return c.eval().cuda(),prior
class Combined:
    def __init__(self,a,b,router,fixed,method):
        self.a=a;self.b=b;self.net=router;self.fixed=fixed
        self.atoms=a.atoms;self.nb=a.nb;self.bits=a.bits;self.cost=a.cost;self.method=method
        self.depth=0;self.log=[]
    def rank(self,x,lo,hi,used):
        logits,v,free,l,h,valid=self.a.rank(x,lo,hi,used)
        second=self.b.order(v,lo,hi,l,h,valid).masked_fill(~valid,-1.e7)
        p=logits.softmax(1);q=second.softmax(1)
        if self.method in ('equal','prior'):
            z=torch.full_like(p[:,0],.5 if self.method=='equal'else self.fixed)
        else:
            z=self.net(gate_features(lo,hi,used,valid,p,q)).flatten().sigmoid()
            if self.method=='hard':z=(z>.5).float()
        if self.depth%4==0:self.log.append(z)
        self.depth+=1
        mixed=p*(1-z[:,None])+q*z[:,None]
        score=mixed.clamp_min(1e-32).log().masked_fill(~valid,-1.e7)
        return score,v,free,l,h,valid
def compute(s,key,x,y):
    seed_all(s)
    width=int(key[-1])if key[-1].isdigit()else 4
    if key[-1].isdigit():net=restore(s,key[:-1])
    else:net=Combined(restore(s,'old'),restore(s,'new'),*restore_control(s),key)
    torch.cuda.reset_peak_memory_stats()
    t=time.perf_counter()
    path,hit,eligible,q=inv.peel_batch(net,x,y,width)
    gate=np.array([])if key[-1].isdigit()else torch.cat(net.log).cpu().numpy()
    assert len(gate)in (0,len(x))
    return dict(path=path,fit=(hit.sum(1)>0),options=eligible.sum(1),gate=gate),dict(seconds=time.perf_counter()-t,slots=600+1920*width,model_passes=1 if key[-1].isdigit()else 2,mem=torch.cuda.max_memory_allocated(),health=safety())
def guard():
    if left()<5950 or (X/'PAUSE').exists()or (X/'freeze.json').exists():raise InterruptedError()
    safety()
def run():
    cfg=check()
    assert js('five-results.json')['seeds']==list(f.IDS)and Path('five-verified.json').exists()
    data=get_np(U/'questions.npz')
    for s in f.IDS:
        if (box(s)/'sent.json').exists():continue
        if left()<6400:break
        guard()
        with job(f'reuse-slow-{s}'):slow(s)
        with job(f'reuse-router-{s}'):fit_router(s)
        with job(f'reuse-predict-{s}'):
            accepted={}
            for key in SOLVERS:
                guard()
                d=box(s)/(key+'.json')
                if not d.exists():
                    value,cost=compute(s,key,data['x'],data['y'])
                    cost.update(digest=save_np(d.with_suffix('.npz'),**value))
                    put(d,cost)
                r=js(d)
                assert fh(d.with_suffix('.npz'))==r['digest']
                accepted[key]=fh(d)
                state('selector','forecast',f'seed {s} {key} sealed',None)
            print(now(),s,'submitted',put(box(s)/'sent.json',dict(plan=fh('reuse-lock.json'),base=cfg['parents'][str(s)],updated=fh(f.Y/f'wide-{s}/4096.pt'),slow=fh(box(s)/'slow/4096.pt'),gate=fh(box(s)/'tuned.json'),pred=accepted)),flush=True)
    ids=[i for i in f.IDS if (box(i)/'sent.json').exists()]
    assert ids and list(f.IDS[:len(ids)])==ids
    print(put(U/'predicted.json',dict(lock=fh('reuse-lock.json'),completed={s:fh(box(s)/'sent.json')for s in ids})))
if __name__=='__main__':run()
