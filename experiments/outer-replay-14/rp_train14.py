"""One optimizer trajectory yields two independent readouts. No evaluation panel is loaded here."""
from trajectory14 import *
def lock14():
    note=read(LOCK14)
    for name,h in note['scripts'].items():assert sha(HOME/name)==h
    assert sha(ORDER)==note['order'] and sig(CFG)==note['recipe'] and sha(PLAN14)==note['indices']
    assert all(sha(CACHE/(n+'.json'))==h for n,h in note['cache'].items())
    return note
def basepath(pool,seed,arm):return FIT/pool/(str(seed)+'-'+arm)
def equal_prefix(root,out):
    first=basepath(out['meta']['pool'],out['meta']['seed'],'A')
    info=read(first/'complete.json')
    assert info['meta']==out['meta']
    assert info['initial']==out['initial']
    for a,b in zip(info['checks'][:5],out['checks'][:5],strict=True):
        assert a['observations']==b['observations'] and a['step']==b['step']
    aa,bb=[torch.load(parent/'2250.pt',weights_only=True,map_location='cpu') for parent in (first,root)]
    assert not aa.pop('decay') and bb.pop('decay') and equal_tree(aa,bb)
def fit(pool,seed,arm,data,dev,note):
    start_s=time.perf_counter()
    root=basepath(pool,seed,arm)
    ix,meta=stream14(pool,seed)
    grant=sha(LOCK14)
    final=root/'complete.json'
    if final.exists():
        result=read(final)
        assert result['meta']==meta and result['protocol']==grant
        assert all(sha(root/(str(z['step'])+'.pt'))==z['file'] for z in result['checks'])
        return pin(final)
    safe(True,250000000)
    assert (CUTOFF-now()).total_seconds()>note['per_fit_s']*.7
    p=pools()[pool]
    assert meta['indices']==note['allocation'][pool]
    print('begin',pool,seed,arm,round(elapsed(),2),flush=True)
    source=torch.as_tensor(ix,device='cuda')
    model=Engine(seed,data,source,arm=='B')
    rows=torch.as_tensor(p[:1024],device='cuda')
    if pool in ['full','half']:
        previous=fast(HIST13/'model'/str(len(p)*4)/str(seed)/'result.json.gz')
        assert previous['meta']['stream']==meta['draw'] and previous['meta']['initial']==model.initial
    result=dict(meta=meta,arm=arm,initial=model.initial,checks=[],old=[],protocol=grant)
    history=[];rates=[]
    for last in POINTS:
        stats=[]
        while model.t<last:
            if model.t%100==0:safe()
            grad,lr=model.advance()
            stats.append(grad);rates.append(lr)
        if stats:
            curr=torch.stack(stats).cpu().numpy()
            assert np.isfinite(curr).all()
            history.extend(curr)
        else:curr=np.zeros((0,4))
        model.verify()
        observed=model.observe(rows,dev)
        if pool in ['full','half'] and (last==MID or last==STEPS and arm=='A'):
            result['old'].append(old_check(model,len(p),seed))
        ck=model.snapshot(meta,last in (MID,STEPS))
        path=root/(str(last)+'.pt')
        if path.exists():
            assert equal_tree(torch.load(path,map_location='cpu',weights_only=True),ck)
            checkpoint=sha(path)
        else:checkpoint=write_state(path,ck)
        check=dict(step=last,observations=observed,file=checkpoint,at=round(time.perf_counter()-start_s,4),
              gradient=float(curr[:,3].mean()) if stats else None,
              clip=int((curr[:,3]>CFG['clip']).sum()),updates=len(curr),
              lr=rates[-1] if rates else [CFG['encoder'],CFG['reader']])
        result['checks'].append(check)
        if last in (MID,STEPS):print('step',last,check['at'],flush=True)
    if arm=='B' and pool in ['full','half']:equal_prefix(root,result)
    assert len(history)==len(rates)==model.t==STEPS
    raw=np.array(history)
    result.update(wall=time.perf_counter()-start_s,peak=torch.cuda.max_memory_allocated(),clipped=int((raw[:,3]>CFG['clip']).sum()),
                  nonfinite=int((~np.isfinite(raw)).sum()),skipped=0)
    assert not result['nonfinite']
    steps=root/'steps.npz'
    if not steps.exists():atomic(steps,lambda f:np.savez_compressed(f,objective=raw,rates=np.array(rates,dtype='float64')))
    with np.load(steps,allow_pickle=False) as test:
        assert np.array_equal(test['objective'],raw) and np.array_equal(test['rates'],rates)
    result['trace']=sha(steps)
    put(final,result)
    return pin(final)
def main14():
    safe()
    note=lock14()
    assert r.init_device()=='cuda'
    data,dev=cached('train','cuda'),cached('dev','cuda')
    refs=[]
    for pool,seed,arm in note['runs']:
        refs.append(fit(pool,seed,arm,data,dev,note))
        gc.collect()
    locks=[]
    for ref in refs:
        z=fast(open_pin(ref))
        for i,label in enumerate(('AC' if z['arm']=='A' else 'BD')):
            p=min(z['checks'][1:],key=lambda p:(p['observations'][i]['dev']['mse'],p['step']))
            locks.append(dict(pool=z['meta']['pool'],seed=z['meta']['seed'],group=label,step=p['step'],
                 mse=p['observations'][i]['dev']['mse'],file=p['file'],hash=p['observations'][i]['weight']))
    table('stopping.csv',locks)
    put(JOB/'selection.json',dict(protocol=sha(LOCK14),stopping=sha(RES/'stopping.csv'),runs=refs,
          time=now().isoformat(),peak=torch.cuda.max_memory_allocated()))
    print('locked early selections',len(locks),flush=True)
if __name__=='__main__':main14()
