"""V8 FP32, fixed three-member EMA. No validation-dependent selection."""
from bv import *
import math,copy
from collections import Counter,defaultdict
import labels8 as labels,model8 as m
from model8 import torch,nn,F,np
from corpus import KEYS
BATCH=dict(NA=32,NB=24,NC=24,RA=16,RB=12,RC=12,world=40,future=64)
CFG=dict(seeds=list(m.SEEDS),batch=BATCH,encoder=.0001,reader=.00035,clip=2.,decay=.01,beta=2**(-1/128),
        relative=.25,group_weights=[1.,1.,1.,1.],natural_fraction=.85,selection='fixed last-step EMA',
        hp_unit=20,scale=labels.SCALE,optimizer='AdamW',schedule='flat first half, cosine to 0.1',tf32=False)
def factor(t,steps):
    mid=steps//2
    return 1. if t<=mid else .1+.45*(1+math.cos(math.pi*(t-mid)/(steps-mid)))
def read_cache(cache,device):
    src=load(cache/'cache.json')
    assert src['phase'] in ['training','probe','dev']
    assert digest(cache/'meta.gz')==src['meta']
    pt=U/src['cache']['path']
    assert digest(pt)==src['cache']['sha']
    v=torch.load(pt,weights_only=True,map_location=device)
    pack=m.Pack(v)
    return pack,v['labels'],v['mask'],load(cache/'meta.gz')
def draw(meta,steps,seed):
    rng=np.random.Generator(np.random.PCG64(seed+261219))
    index=meta['index'];support=meta['support']
    mats=[];exposure={}
    for k,n in BATCH.items():
        ix=np.array(support[k],dtype=np.int64)
        if k in ('world','future'):
            # Fixed mixture, uniform source world then actually observed state.
            groups=defaultdict(Counter)
            for i in ix:
                x=index[i]
                groups[x[3]][x[1]]+=1
            def weight(i):
                z=index[i];origin=z[3]
                a=CFG['natural_fraction'] if origin=='natural' else 1-CFG['natural_fraction']
                g=groups[origin]
                return a/(len(g)*g[z[1]])
            p=np.array(list(map(weight,ix)))
            mat=rng.choice(ix,(steps,n),p=p/p.sum())
        else:
            g=4 if k[-1] in 'AC' else 1
            groups=ix.reshape(-1,g)
            count=steps*n//g
            orders=np.concatenate([rng.permutation(len(groups)) for _ in range(math.ceil(count/len(groups)))])[:count]
            mat=groups[orders].reshape(steps,n)
        exposure[k]=dict(total=mat.size,unique=len(np.unique(mat)),available=len(ix))
        mats.append(mat)
    return np.concatenate(mats,axis=1),exposure

def tensors(device):
    return torch.tensor(labels.BINARY,device=device),torch.tensor([i for i in range(len(labels.YF)) if i not in labels.BINARY],device=device)
def objective(current,future,truth,mask,binary,continuous):
    n=sum(list(BATCH.values())[:3]);r=sum(list(BATCH.values())[:7])
    loss=current[:r];y=truth[:r,:4]
    errors=loss-y
    sq=errors.square()
    bce=F.binary_cross_entropy_with_logits(loss[:,1],y[:,1],reduction='none')
    loss4=torch.stack([sq[:,0],bce,sq[:,2],sq[:,3]],1)
    def means(values,valid):
        num=valid.sum(0)
        return ((values*valid).sum(0)/num.clamp_min(1)).sum()/(num>0).sum().clamp_min(1)
    def spread(z,g):
        diff=z.reshape(-1,4)[:,:g]
        return (diff-diff.mean(1,keepdim=True)).square().mean()
    relative=[];i=0
    for k,b in list(BATCH.items())[:6]:
        if k[-1]!='B':relative.append(spread(errors[i:i+b,0],3 if k[-1]=='A' else 4))
        i+=b
    hn=means(loss4[:n],mask[:n,:4])
    hr=means(loss4[n:],mask[n:r,:4])
    nloss=hn+CFG['relative']*(relative[0]+relative[1])/2
    rloss=hr+CFG['relative']*(relative[2]+relative[3])/2
    f=future[r:];y=truth[r:];valid=mask[r:]
    ferrors=(f-y).square()
    ft=F.binary_cross_entropy_with_logits(f[:,binary],y[:,binary],reduction='none')
    fl=means(torch.cat([ferrors[:,continuous],ft[:,:-3]],1),torch.cat([valid[:,continuous],valid[:,binary[:-3]]],1))
    long=means(ft[:,-3:],valid[:,18:])
    family=torch.stack([nloss,rloss,fl,long])
    return family.mean(),torch.cat([family,torch.stack([hn,hr,*relative])])
def optimizer(net):
    enc=set(m.v7.BuildEncoder().state_dict())
    p=[[],[]]
    for name,v in net.named_parameters():p[int(name not in enc)].append(v)
    return torch.optim.AdamW([dict(params=g,lr=r) for g,r in zip(p,(CFG['encoder'],CFG['reader']))],
                             foreach=True,weight_decay=CFG['decay'])
def restore_model(seed,device,ck=None):
    net,how=m.init(seed)
    net.to(device);opt=optimizer(net)
    ema=copy.deepcopy(net.state_dict())
    if ck:
        z=torch.load(ck,weights_only=True,map_location='cpu')
        assert z['seed']==seed and z['cfg']==CFG
        net.load_state_dict(z['model']);opt.load_state_dict(z['opt'])
        ema={k:v.to(device) for k,v in z['ema'].items()}
    return net,opt,ema,how
def progress(net,opt,ema,data,ix,t,steps,diag=False):
    pack,y,valid,binary,continuous=data
    opt.zero_grad(set_to_none=True)
    for group,rate in zip(opt.param_groups,[CFG['encoder'],CFG['reader']]):group['lr']=rate*factor(t,steps)
    c,f=net(pack,ix)
    loss,terms=objective(c,f,y[ix],valid[ix],binary,continuous)
    report=None
    if diag:
        report=[]
        for i in range(4):
            g=torch.autograd.grad(terms[i],net.parameters(),retain_graph=True,allow_unused=True)
            report.append(float(sum(x.square().sum() for x in g if x is not None).sqrt()))
    loss.backward()
    norm=torch.nn.utils.clip_grad_norm_(net.parameters(),CFG['clip'],error_if_nonfinite=True,foreach=True)
    opt.step()
    with torch.no_grad():torch._foreach_lerp_(list(ema.values()),list(net.state_dict().values()),1-CFG['beta'])
    return torch.cat([terms.detach(),norm[None]]),report
def trajectory(cache,dest,seed,steps,device):
    safe()
    d=dest/str(seed)
    if (d/'complete.json').exists():return load(d/'complete.json')
    begin=time.time()
    pack,y,valid,meta=read_cache(cache,device)
    seq,exposure=draw(meta,steps,seed)
    idx=torch.from_numpy(seq).to(device)
    data=(pack,y,valid,*tensors(device))
    checkpoints=[steps*i//4 for i in range(1,5)]
    old=[t for t in checkpoints if (d/f'{t}.json').exists()]
    last=old[-1] if old else 0
    previous=load(d/f'{last}.json') if last else None
    if previous:
        assert previous['path']==(d/f'{last}.pt').relative_to(U).as_posix()
        assert previous['sha']==digest(d/f'{last}.pt') and previous['stream']==hashlib.sha256(seq.tobytes()).hexdigest()
    net,opt,ema,how=restore_model(seed,device,d/f'{last}.pt' if last else None)
    ready=time.time()
    diag={};interval=[];short={}
    for t in range(last+1,steps+1):
        if t%64==1:safe()
        v,g=progress(net,opt,ema,data,idx[t-1],t,steps,t in (1,steps//2,steps))
        interval.append(v)
        if g:diag[str(t)]=g
        if t>steps//2 and t<=steps//2+8:short[t]=[m.fingerprint(net.state_dict()),m.fingerprint(ema)]
        if t in checkpoints:
            result=torch.stack(interval).mean(0).cpu().tolist()
            interval=[]
            ref=m.publish(d/f'{t}.pt',dict(cfg=CFG,seed=seed,step=t,steps=steps,model=net.state_dict(),ema=ema,opt=opt.state_dict()))
            report=dict(ref,seed=seed,step=t,steps=steps,ema=m.fingerprint(ema),raw=m.fingerprint(net.state_dict()),metrics=result,
                wall=time.time()-ready,diag=diag,stream=hashlib.sha256(seq.tobytes()).hexdigest(),short=short,cache=digest(cache/'cache.json'))
            put(d/f'{t}.json',report)
            print(seed,t,round(report['wall'],2),[round(x,5) for x in result[:4]],flush=True)
    mid=steps//2
    ref=load(d/f'{steps}.json')
    net2,opt2,ema2,_=restore_model(seed,device,d/f'{mid}.pt')
    expected=load(d/f'{checkpoints[2]}.json')['short']
    for t in range(mid+1,mid+9):
        progress(net2,opt2,ema2,data,idx[t-1],t,steps)
        assert [m.fingerprint(net2.state_dict()),m.fingerprint(ema2)]==expected[str(t)],('resume',t)
    # A second construction starts from the ancestor only. Reproduce the first checkpoint from scratch on seed one.
    if seed==m.SEEDS[0]:
        new,adam,avg,_=restore_model(seed,device)
        t0=steps//4
        for t in range(1,t0+1):
            if t%128==1:safe()
            progress(new,adam,avg,data,idx[t-1],t,steps)
        early=load(d/f'{t0}.json')
        assert m.fingerprint(new.state_dict())==early['raw'] and m.fingerprint(avg)==early['ema']
    cold=m.cold(ref)
    assert m.fingerprint(cold.state_dict())==ref['ema']
    final=dict(seed=seed,steps=steps,exposure=exposure,transfer=how,final=ref,resumed_steps=8,
        repeated=steps//4 if seed==m.SEEDS[0] else 0,seconds=time.time()-begin,warm_start=ready-begin)
    put(d/'complete.json',final)
    return final
def fit(name,cache,steps):
    dev='cuda'
    assert torch.cuda.is_available()
    m.configure()
    dest=U/'models'/name
    tic=time.time()
    with mutex('train'):
        assert not (dest/'frozen.json').exists()
        runs=[trajectory(cache,dest,s,steps,dev) for s in m.SEEDS]
        lock=dict(dataset=digest(cache/'cache.json'),cfg=CFG,t=stamp(),steps=steps,nets=[r['final'] for r in runs],
              seconds=time.time()-tic,peak=torch.cuda.max_memory_allocated(),torch=str(torch.__version__),gpu=torch.cuda.get_device_name())
        put(dest/'frozen.json',lock)
        print('frozen',name,lock['seconds'],lock['peak'],flush=True)
def main(name):
    if name=='pilot':fit(name,U/'cache/probe',160)
    elif name=='main':
        plan=load(OUT/'learning-lock.json')
        assert plan['cfg']==CFG and plan['cache']==digest(U/'cache/training/cache.json')
        fit(name,U/'cache/training',plan['steps'])
    else:raise ValueError(name)
if __name__=='__main__':run(main)
