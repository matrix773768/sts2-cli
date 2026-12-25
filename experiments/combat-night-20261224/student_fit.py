"""Small isolated CPU-deployable, multi-label proposal head. No Actor, C, B or formal model changes.
Weights are chosen using monitor donors only. All inputs are public or known tree features.
"""
from nbase import *
from fitlock import Z
import io,numpy as np,math
def load(tags):
    chunks=[];meta=[];ids=set();n=0;proof={}
    for tag in tags:
        q=Z/tag
        m=read(q/'packed.json');assert fh(q/'complete.gz')==m['source']
        proof[tag]=fh(q/'packed.json')
        for i,h,c in m['shards']:
            assert i not in ids;ids.add(i)
            f=q/'packed'/f'{i}.gz';assert fh(f)==h
            with np.load(io.BytesIO(gzip.decompress(f.read_bytes())),allow_pickle=False)as batch:
                x,a=batch['x'],batch['meta']
                assert x.dtype in (np.int32,np.int16) and np.max(x[:,64])<2816
                x=np.column_stack([np.clip(x[:,:64],-2000,2000),x[:,64:]]).astype('<i2')
            assert x.shape==(c['observed'],66)
            assert np.all((a[:,0]%7==0)==a[:,5]) and np.all(a[:,0]//224==i)
            a[:,2]+=n;n+=len(x);chunks.append(x);meta.append(a)
    assert sorted(ids)==list(range(len(ids)))
    meta=np.concatenate(meta);data=np.concatenate(chunks);del chunks
    assert n==sum(int(v) for v in meta[:,3]) and len({tuple(x[:2])for x in meta})==len(meta)
    return data,meta,proof
def evaluate(data,meta,scores):
    # Diagnostic ranking on the branches actually visited by a much wider teacher.
    stat=Counter();seen=Counter()
    for i,k,start,n,heavy,mon,maxstep,has,kill in meta:
        if not mon or not heavy:continue
        mask=data[start:start+n,65];steps=data[start:start+n,64]
        a=scores[start:start+n]
        exact=mask&1>0;near=mask&2>0;win=mask&4>0
        late=exact & (steps>=192)
        stat['roots']+=1
        if not (exact.any() or near.any() or win.any()):continue
        order=np.argsort(-a,kind='stable')
        at=min(n,max(4,int(n*.2)))
        picks=order[:at];fifo=np.arange(at)
        for field,b in [('chosen',exact),('near',near),('win',win),('late',late)]:
            if not b.any():continue
            seen[field]+=1
            stat[field]+=float(b[picks].sum()/b.sum())
            stat[field+'_any']+=float(b[picks].any())
            stat[field+'_all']+=float(b[picks].sum()==b.sum())
            stat[field+'_fifo']+=float(b[fifo].sum()/b.sum())
    result={k:v/seen[k.split('_')[0]]for k,v in stat.items()if k!='roots'}
    result.update({'n_'+k:v for k,v in seen.items()});result['monitored']=stat['roots']
    result['pick_metric']=sum(result.get(k,0)*t for k,t in (('chosen',3),('near',1),('late',2),('win',1)))/7
    return result
def forward_cpu(x,w):
    a=np.clip((x-np.asarray(w['mu'],dtype=np.float32))*np.asarray(w['scale'],dtype=np.float32),-6,6)
    h=np.maximum(a@np.asarray(w['w1'],dtype=np.float32).T+np.asarray(w['b1'],dtype=np.float32),0)
    return h@np.asarray(w['w2'],dtype=np.float32).T+np.asarray(w['b2'],dtype=np.float32)
def rust(w):
    # No external inference engine. Plain f32 arrays are read only by the queue.
    def literal(a):
        if isinstance(a,list):return '['+','.join(literal(v) for v in a)+']'
        return f'{float(a):.10e}_f32'
    return ''.join('pub(super) const '+name.upper()+':'+size+'='+literal(w[name])+';\n'for name,size in [
        ('mu','[f32;64]'),('scale','[f32;64]'),('w1','[[f32;64];24]'),('b1','[f32;24]'),('w2','[[f32;24];4]'),('b2','[f32;4]')])
def run(tag,tags,epochs='14',seed='20261225'):
    import torch
    torch.set_num_threads(2);torch.set_num_interop_threads(1)
    torch.manual_seed(int(seed));np.random.seed(int(seed))
    torch.set_float32_matmul_precision('highest')
    checktime(3400);guard(1.2e9)
    start=clock();x,m,proof=load(tags.split(','));n=len(x)
    assert n<12e6
    dev='cuda:0'if torch.cuda.is_available() and torch.cuda.mem_get_info()[0]>3.4e9 else 'cpu'
    # Estimate normalization on fit data alone, accumulating small chunks.
    ix=m[:,5]==0
    val=np.repeat(~ix,m[:,3]);valid=np.flatnonzero(val)
    assert len(valid) and len(valid)<len(x)
    weights=np.repeat(np.where(m[:,4],1.,.3).astype(np.float32),m[:,3])
    train=np.flatnonzero(~val)
    ss=np.zeros(64);ss2=ss.copy()
    for j in range(0,len(train),262144):
        a=x[train[j:j+262144],:64].astype(np.float64)
        ss+=a.sum(0);ss2+=(a*a).sum(0)
    mu=(ss/len(train)).astype('f4');std=np.sqrt(np.maximum(ss2/len(train)-mu.astype(float)**2,.04)).astype('f4')
    loc=Z/'models'/tag;assert not loc.exists()
    config=dict(inputs=proof,settings=[seed,epochs],fold='rank%7==0 monitor by master',sizes=[n,len(train),len(valid)],
        donors=[len(set(m[m[:,5]==j,0].tolist()))for j in (0,1)],schema='public 64 -> ReLU 24 -> W chosen / near 0.5 or best win / win / candidate',
        precision='fp32',device=dev,device_name=torch.cuda.get_device_name() if dev!='cpu'else 'cpu',
        train_script=fh(Path(__file__)),source=fh(H/'sibling.rs'),select='best weighted top-20% ranking on unseen monitor donors only',
        positive=[290,12,20,1],channels=[1,.53,.37,.22],at=now(),torch=torch.__version__)
    put(loc/'args.json',config)
    data=torch.from_numpy(x).to(dev);pool=torch.from_numpy(train).to(dev)
    scal=torch.from_numpy(1/std).to(dev);avg=torch.from_numpy(mu).to(dev)
    weight=torch.from_numpy(weights).to(dev)
    classes=torch.tensor([1,2,4,8],device=dev,dtype=torch.int16)
    alpha=torch.tensor(config['positive'],device=dev,dtype=torch.float32)
    beta=torch.tensor(config['channels'],device=dev,dtype=torch.float32)
    trainer=torch.nn.Sequential(torch.nn.Linear(64,24),torch.nn.ReLU(),torch.nn.Linear(24,4)).to(dev)
    optim=torch.optim.AdamW(trainer.parameters(),lr=.006,weight_decay=.0008)
    criterion=torch.nn.BCEWithLogitsLoss(pos_weight=alpha,reduction='none')
    total=int(epochs);batch=8192
    best=-1;logs=[]
    for epoch in range(total):
        checktime(3000)
        lr=.0004+.0056*.5*(1+math.cos(math.pi*epoch/max(1,total-1)))
        optim.param_groups[0]['lr']=lr
        order=pool[torch.randperm(len(pool),device=dev)]
        losses=torch.zeros((),device=dev)
        for i in range(0,len(order),batch):
            idx=order[i:i+batch];q=data.index_select(0,idx)
            a=((q[:,:64].float()-avg)*scal).clamp_(-6,6)
            y=(q[:,65:66].bitwise_and(classes)!=0).float()
            optim.zero_grad(set_to_none=True)
            z=trainer(a);loss=(criterion(z,y)*beta).sum(1).mul(weight.index_select(0,idx)).mean()
            loss.backward();optim.step();losses+=loss.detach()*len(idx)
        with torch.no_grad():
            val_score=[]
            for r in range(0,len(valid),65536):
                a=data.index_select(0,torch.from_numpy(valid[r:r+65536]).to(dev))
                val_score.append(trainer(((a[:,:64].float()-avg)*scal).clamp_(-6,6)).cpu().numpy())
            point=np.concatenate(val_score)
        assert np.isfinite(point).all()
        ranks=np.zeros(n,dtype=np.float32)
        ranks[valid]=point@np.asarray([.57,.30,.09,.04],dtype=np.float32)
        metrics=evaluate(x,m,ranks)
        capture=lambda t:t.detach().cpu().numpy().tolist()
        w=dict(mu=mu.tolist(),scale=(1/std).tolist(),w1=capture(trainer[0].weight),b1=capture(trainer[0].bias),w2=capture(trainer[2].weight),b2=capture(trainer[2].bias))
        diff=np.max(np.abs(forward_cpu(x[valid[:10000],:64].astype('f4'),w)-point[:10000]))
        assert diff<5e-4,diff
        h=put(loc/f'e{epoch:02d}.gz',w)
        record=dict(epoch=epoch,lr=lr,loss=float(losses)/len(train),wall=clock()-start,metrics=metrics,weights=h,cpu_delta=float(diff))
        logs.append(record)
        print(now(),tag,epoch,round(record['loss'],4),round(metrics['pick_metric'],4),round(metrics.get('chosen',0),3),
            round(metrics.get('late',0),3),flush=True)
        if metrics['pick_metric']>best:best=metrics['pick_metric'];chosen=epoch
    file=loc/f'e{chosen:02d}.gz';w=read(file)
    assert fh(file)==logs[chosen]['weights']
    out=put(loc/'student.rs',rust(w))
    put(loc/'curve.json',dict(history=logs,chosen=chosen,head=out,args=fh(loc/'args.json'),time=clock()-start,
                                memory=torch.cuda.max_memory_allocated()if dev!='cpu'else 0))
    print('picked',chosen,logs[chosen],out)
