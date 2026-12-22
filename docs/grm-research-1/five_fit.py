"""Restartable curriculum interventions. Checkpoints before queries. No selection from task scores."""
from lesson5 import *
from lab import io,time,raw,json,os,Counter
import inverse_fit as inv
from integer_check import execute
import math
from flat import seed_all,torch
def starter(arm,s):
    seed_all(s)
    cfg=ROUTES[arm]
    net=inv.Peel('learn').cuda() if cfg is None else inv.load(cfg[0],s,cfg[1])
    opt=torch.optim.AdamW(net.parameters(),lr=.001,fused=True)
    return net,opt,streams(s)
def write(t,net,opt,rng,step,meta):
    buf=io.BytesIO()
    torch.save(dict(net=net.state_dict(),opt=opt.state_dict(),torch=torch.get_rng_state(),cuda=torch.cuda.get_rng_state()),buf)
    name=t/f'{step}.pt'
    assert not name.exists()or fh(name)==sha(buf.getvalue())
    put(name.with_suffix('.json'),dict(sha=put(name,buf.getvalue()),rng=[r.bit_generator.state for r in rng],**meta))
def read(t,s,arm,step):
    net,opt,rng=starter(arm,s)
    b=t/f'{step}.pt';k=js(b.with_suffix('.json'))
    assert fh(b)==k['sha']
    data=torch.load(b,map_location='cuda',weights_only=True)
    net.load_state_dict(data['net']);opt.load_state_dict(data['opt'])
    torch.set_rng_state(data['torch'].cpu());torch.cuda.set_rng_state(data['cuda'].cpu())
    for r,j in zip(rng,k['rng']):r.bit_generator.state=j
    return net,opt,rng
def infer(t,step,net,data):
    c,p,x,y=data
    file=t/f'{step}.npz'
    out=t/f'{step}-query.json'
    if out.exists():
        v=js(out)
        assert v['hash']==fh(file)and v['weights']==fh(t/f'{step}.pt')
        return
    a=time.perf_counter()
    net.eval()
    path,hits,ch,quality=inv.peel_batch(net,x[:,:,:16].copy(),y[:,:16].copy(),4)
    value,_=execute(path,x,True)
    ok=value==y
    match=ok[:,:16].all(1);score=ok[:,16:]
    assert (match==(hits.sum(1)>0)).all()
    results=dict(path=path,fit=match,correct=score.all(1),n=score.sum(1),regular=score[:,:64].all(1),large=score[:,64:].all(1),allowed=ch.sum(1))
    if not file.exists():save_np(file,**results)
    else:
        cache=get_np(file)
        assert all(np.array_equal(cache[k],u)for k,u in results.items())
    put(out,dict(step=step,hash=fh(file),weights=fh(t/f'{step}.pt'),seconds=time.perf_counter()-a,health=safety(),memory=torch.cuda.max_memory_allocated()))
def fit(arm,s,t,data,ids):
    source=ROUTES[arm]
    parent=None if source is None else fh(inv.where(source[0],s)/f'{source[1]}.pt')
    put(t/'identity.json',dict(arm=arm,seed=s,parent=parent,plan=fh('five-lock.json'),doses=STAGES))
    existing=[int(p.stem)for p in t.glob('*.json')if p.stem.isdigit()]
    latest=max(existing,default=0)
    torch.cuda.reset_peak_memory_stats()
    if not existing:
        net,opt,rng=starter(arm,s)
        write(t,net,opt,rng,0,dict(update=0))
    else:net,opt,rng=read(t,s,arm,latest)
    if latest in STAGES:infer(t,latest,net,data)
    print(now(),'enter',arm,s,latest,flush=True)
    while latest<STAGES[-1]:
        net.train()
        start=time.perf_counter();b=min(min(v for v in STAGES if v>latest),latest+256)
        hist=Counter();values=[]
        for i in range(latest,b):
            n,examples=draw(rng,arm,ids)
            hist[n]+=1
            batch=tuple(torch.as_tensor(u,device='cuda')for u in examples)
            lr=.00008+.0007*(1+math.cos(math.pi*i/4095))
            opt.param_groups[0]['lr']=lr
            values.append(inv.update(net,opt,batch))
        loss,accuracy=torch.stack(values).mean(0).tolist()
        assert 0<=loss<30
        elapsed=time.perf_counter()-start
        speed=(b-latest)/elapsed
        pause=(X/'PAUSE').exists()or left()<6940
        record=dict(update=b,from_step=latest,seconds=elapsed,rate=speed,lr=lr,loss=loss,accuracy=accuracy,n=hist,health=safety(),memory=torch.cuda.max_memory_allocated())
        write(t,net,opt,rng,b,record)
        if b in STAGES:infer(t,b,net,data)
        latest=b
        state('five-item-transfer',arm,f'seed {s} step {b} saved with Adam and streams',math.ceil((4096-b)/speed))
        if pause:return
    q=[js(t/f'{k}-query.json')for k in STAGES]
    put(t/'done.json',q)
    print(now(),'finished',s,arm,len(q),flush=True)
def run(seeds):
    assert not (X/'freeze.json').exists()
    data,ids=validate()
    for s in seeds:
        assert s in IDS
        for arm in ROUTES:
            t=Y/f'{arm}-{s}'
            if (t/'done.json').exists():continue
            if (X/'PAUSE').exists()or left()<7220:print('reserve',left());return
            with job(f'five-fit-{arm}-{s}'):fit(arm,s,t,data,ids)
            if not (t/'done.json').exists():return
if __name__=='__main__':run([int(i)for i in sys.argv[1:]]or list(IDS))
