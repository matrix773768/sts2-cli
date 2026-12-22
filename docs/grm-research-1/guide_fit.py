"""Resumable synthetic pretraining. Development-only; distinct tasks from the sealed exam."""
from guide import *
from numeric_search import score_batch,stats
import math
STEPS=(512,2048,8192,16384,32768,49152)
FILES=['guide_fit.py','guide.py','numeric_search.py','numbers_io.py','flat.py','lab.py']
def path(kind,seed):
    assert kind.isidentifier()
    return D/'induction'/kind/str(seed)
def save(path0,step,net,opt,stream):
    b=io.BytesIO()
    torch.save(dict(weights=net.state_dict(),adam=opt.state_dict(),rng=torch.get_rng_state(),cuda=torch.cuda.get_rng_state()),b)
    f=path0/(str(step)+'.pt')
    h=put(f,b.getvalue())
    put(f.with_suffix('.json'),dict(sha=h,step=step,stream=stream.bit_generator.state))
def restore(kind,seed,step,device='cuda',training=False):
    p=path(kind,seed)
    z=js(p/'recipe.json')
    assert all(fh(k)==v for k,v in z['files'].items())
    r=js(p/(str(step)+'.json'))
    f=p/(str(step)+'.pt')
    assert fh(f)==r['sha'] and step==r['step']
    s=torch.load(f,map_location=device,weights_only=True)
    net=Guide(z['arch']).to(device)
    net.load_state_dict(s['weights'])
    if not training:return net.eval()
    opt=torch.optim.AdamW(net.parameters(),lr=.001,fused=True)
    opt.load_state_dict(s['adam'])
    torch.set_rng_state(s['rng'].cpu());torch.cuda.set_rng_state(s['cuda'].cpu())
    stream=np.random.default_rng();stream.bit_generator.state=r['stream']
    return net,opt,stream
def quick(net,step,probe):
    c,pos,x,y=probe
    net.eval()
    p,m,s=score_batch(net,x[:,:,:16],y[:,:16],4,5)
    good,hits,dev=stats(probe,p,m,16,64)
    v={}
    for kind in ['source','transfer','deep']:
        ix0=[i for i,r in enumerate(c)if r[1]==kind]
        v[kind]=[int(good[ix0].sum()),len(ix0)]
    net.train()
    return v
def fit(kind,seed,stop=49152,top=4,reserve=6000):
    assert stop in STEPS and not Path('freeze.json').exists()
    seed_all(seed)
    path0=path(kind,seed)
    bank=training_bank()
    arch=kind.split('_')[0]
    b=96
    stream=np.random.default_rng(seed+735000)
    net=Guide(arch).cuda()
    opt=torch.optim.AdamW(net.parameters(),lr=.001,fused=True)
    info=dict(kind=kind,arch=arch,seed=seed,batch=b,top=top,steps=STEPS,files={k:fh(k)for k in FILES},params=sum(p.numel()for p in net.parameters()))
    put(path0/'recipe.json',info)
    snapshots=[int(f.stem)for f in path0.glob('*.json')if f.stem.isdigit()]
    start=max(snapshots+[0])
    if start>=stop:return
    if start:net,opt,stream=restore(kind,seed,start,training=True)
    probe=evaluation(83425,4,10)
    print(now(),kind,seed,'start',start,stop,flush=True)
    last=start
    torch.cuda.reset_peak_memory_stats()
    for i in range(start,stop,512):
        t=time.perf_counter();tot=Counter();v=[]
        for u in range(i,i+512):
            # Heterogeneous support at adaptation. Mix sizes in training.
            n=[4,8,16,16,32][int(stream.integers(5))]
            pkt=batch(stream,bank,b,n,top,'cuda')
            tot[n]+=1
            lr=.00008+.0007*(1+math.cos(math.pi*u/(STEPS[-1]-1)))
            opt.param_groups[0]['lr']=lr
            v.append(training_step(net,opt,pkt))
        loss,top1=torch.stack(v).mean(0).tolist()
        assert math.isfinite(loss)
        elapsed=time.perf_counter()-t;speed=512/elapsed
        step=i+512
        row=dict(step=step,seconds=elapsed,rate=speed,loss=loss,top=top1,lr=lr,distribution=dict(tot),machine=safety(),gpu=torch.cuda.max_memory_allocated())
        if step in STEPS or step%4096==0:
            save(path0,step,net,opt,stream)
            last=step
        if step in STEPS:
            row['dev']=quick(net,step,probe)
            print(now(),kind,seed,step,round(loss,4),round(top1,3),round(speed,2),row['dev'],flush=True)
        with open(path0/'progress.jsonl','ab')as f:f.write(raw(row)+b'\n')
        state('numeric-development',kind,'seed %d step %d save %d'%(seed,step,last),round((stop-step)/speed))
        if left()<reserve or (X/'PAUSE').exists():
            if last!=step:save(path0,step,net,opt,stream)
            print('stopped safely',step);return
if __name__=='__main__':
    k=sys.argv[1]
    with job('guide-%s-%s'%(k,sys.argv[2])):
        fit(k,*map(int,sys.argv[2:]))
