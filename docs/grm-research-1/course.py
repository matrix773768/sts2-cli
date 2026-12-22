"""Training adapter for same-stream alternative targets. Baseline remains immutable."""
from fit import *
def train(tag,seed,phase,eta,device='cuda'):
    p=check()
    assert phase in ('dev','confirm') and (seed in p['seeds'])==(phase=='confirm')
    assert not Path('freeze.json').exists()
    seed_all(seed)
    path=location(tag,seed)
    rows=training()
    net=build(tag).to(device)
    original=np.array([len(a[3]) for a in rows])
    rows=importlib.import_module(tag).prepare(net,rows)
    settings=p['updates']
    cut=p['steps']
    levels=np.array([j for j,*args in rows])
    data=inputs([a[1:] for a in rows],device)
    matrix=indices(seed,levels,settings)
    samp=torch.as_tensor(matrix,device=device)
    lengths=np.array([len(a[3]) for a in rows],np.int64)
    torch.cuda.reset_peak_memory_stats()
    info=dict(plan=fh('plan.json'),files=file_list(tag),updates=settings,seed=seed,tag=tag,phase=phase,stream=sha(matrix.astype('<i4').tobytes()),params=sum(t.numel()for t in net.parameters()),rows=int(matrix.size),unique=len(np.unique(matrix)),original=int(original[matrix].sum()),labels=int(lengths[matrix].sum()))
    put(path/'recipe.json',info)
    done=max([int(x.stem) for x in path.glob('*.json')if x.stem.isdigit()]+[0])
    if done==cut[-1]:return
    print(now(),'begin',tag,seed,phase,done,info['params'],flush=True)
    restored=None
    if done:
        restored=previous(path,done,device)
        net.load_state_dict(restored['weights'])
        torch.set_rng_state(restored['rng'].cpu());torch.cuda.set_rng_state(restored['cuda'].cpu())
    net.train()
    for stage,n in enumerate(settings):
        begin=sum(settings[:stage])
        if begin+n<=done:continue
        opt=torch.optim.AdamW(net.parameters(),lr=.0015,fused=True)
        if done>begin:opt.load_state_dict(restored['adam'])
        t=time.perf_counter()
        lossbuf=[];start=max(done,begin)
        for u in range(start,begin+n):
            lr=.00015+.000675*(1+math.cos(math.pi*(u-begin)/(n-1)))
            opt.param_groups[0]['lr']=lr
            opt.zero_grad(set_to_none=True)
            idx=samp[u]
            loss=net(*(a[idx] for a in data))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step()
            lossbuf.append(loss.detach())
            step=u+1
            if step%512==0 or step in cut:
                avg=torch.stack(lossbuf).mean().item()
                assert math.isfinite(avg)
                dt=time.perf_counter()-t
                speed=len(lossbuf)/dt
                r=dict(step=step,first=step-len(lossbuf)+1,loss=avg,lr=lr,stage=stage,seconds=dt,rate=speed,memory=torch.cuda.max_memory_allocated(),machine=safety(),labels=int(lengths[matrix[step-len(lossbuf):step]].sum()))
                save=step in cut or step%2048==0
                if save:
                    export(path,step,net,opt,r);done=step
                with open(path/'stats.jsonl','ab')as f:f.write(raw(r)+b'\n')
                state(phase,tag,'seed %s, saved %s, trained %s, rerun identical command'%(seed,done,step),round((eta*cut[-1]+cut[-1]-step)/speed))
                if step in cut:print(now(),tag,seed,step,round(avg,5),round(speed,1),flush=True)
                assert left()>2300 and not (X/'PAUSE').exists()
                lossbuf=[];t=time.perf_counter()
    assert done==cut[-1]
if __name__=='__main__':
    tag,phase=sys.argv[1:3]
    seeds=list(map(int,sys.argv[3:])) or check()['seeds']
    for i,seed in enumerate(seeds):
        with job('fit-%s-%d'%(tag,seed)):
            train(tag,seed,phase,len(seeds)-i-1)
            if phase=='dev':development(tag,seed)
