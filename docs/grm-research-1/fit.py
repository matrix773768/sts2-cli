"""Deterministic paired neural training and saved cold starts. Only visible/* is read."""
from common import *
from flat import *
import math,importlib
ROOT=D/'learn'
def location(tag,seed):
    assert tag.isidentifier()
    return ROOT/tag/str(seed)
def file_list(tag):
    z=['flat.py','fit.py','common.py','api.py','lab.py']
    if tag!='flat':
        mod=importlib.import_module(tag)
        z+=[tag+'.py']+list(getattr(mod,'EXTRA',[]))
    return {f:fh(f) for f in z}
def build(tag):
    return Flat() if tag=='flat' else importlib.import_module(tag).Net()
def export(path,key,net,opt,rec):
    b=io.BytesIO()
    torch.save(dict(weights=net.state_dict(),adam=opt.state_dict(),rng=torch.get_rng_state(),cuda=torch.cuda.get_rng_state(),step=key),b)
    v=put(path/(str(key)+'.pt'),b.getvalue())
    put(path/(str(key)+'.json'),dict(step=key,sha=v,receipt=rec))
def previous(path,key,device):
    info=js(path/(str(key)+'.json'))
    p=path/(str(key)+'.pt')
    assert fh(p)==info['sha'] and key==info['step']
    return torch.load(p,weights_only=True,map_location=device)
def loaded(tag,seed,step,device='cuda'):
    path=location(tag,seed)
    assert js(path/'recipe.json')['files']==file_list(tag)
    m=build(tag).to(device)
    m.load_state_dict(previous(path,step,device)['weights'])
    return m.eval()
def indices(seed,levels,settings,bs=128):
    r=np.random.default_rng(718157+seed)
    out=[]
    for j,n in enumerate(settings):
        pools=[np.where(levels==a)[0] for a in range(j+1)]
        z=np.concatenate([r.choice(p,size=(n,bs if j==0 else 96 if a==j else 32//j))for a,p in enumerate(pools)],1)
        assert z.shape==(n,bs)
        out.append(z)
    return np.concatenate(out,0)
def train(tag,seed,phase,eta,device='cuda'):
    p=check()
    assert phase in ('dev','confirm') and (seed in p['seeds'])==(phase=='confirm')
    assert not Path('freeze.json').exists()
    seed_all(seed)
    path=location(tag,seed)
    rows=training()
    settings=p['updates']
    cut=p['steps']
    levels=np.array([j for j,*args in rows])
    data=inputs([a[1:] for a in rows],device)
    matrix=indices(seed,levels,settings)
    samp=torch.as_tensor(matrix,device=device)
    lengths=np.array([len(a[3]) for a in rows],np.int64)
    torch.cuda.reset_peak_memory_stats()
    net=build(tag).to(device)
    info=dict(plan=fh('plan.json'),files=file_list(tag),updates=settings,seed=seed,tag=tag,phase=phase,stream=sha(matrix.astype('<i4').tobytes()),params=sum(t.numel()for t in net.parameters()),rows=int(matrix.size),unique=len(np.unique(matrix)),labels=int(lengths[matrix].sum()))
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
def development(tag,seed):
    assert seed not in check()['seeds']
    rows=pool_rows(visible('development'))
    out=[]
    for step in js('plan.json')['steps']:
        file=location(tag,seed)/('dev%d.gz'%step)
        if file.exists():v=unpack(file)
        else:
            net=loaded(tag,seed,step)
            v=dev_score(net.generate,rows)
            put(file,v)
        out.append(v['summary'])
    print('dev',tag,seed,out,flush=True)
if __name__=='__main__':
    tag,phase=sys.argv[1:3]
    seeds=list(map(int,sys.argv[3:])) or check()['seeds']
    for i,seed in enumerate(seeds):
        with job('fit-%s-%d'%(tag,seed)):
            train(tag,seed,phase,len(seeds)-i-1)
            if phase=='dev':development(tag,seed)
