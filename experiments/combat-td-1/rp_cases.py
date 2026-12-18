"""Post-hoc transfer of the old, locked predictors. No new tuning, battles or policy claims."""
from dataset import *
from rp_train import setup,cold,torch
from rp_read import scorers
from hashlib import sha256

def report():
    gate(1500000000,True)
    fixed()
    v=Dataset(verify=True)
    f,p=v.fights,v.points
    sel=(f['source']==v.number('source','fresh'))&(f['split']==v.number('split','dev'))
    sel&=np.isin(f['group'],[v.number('group',r) for r in TIERS])
    ids=np.flatnonzero(sel[p['battle']])
    assert len(ids)==28024 and np.all(f['td'][p['battle'][ids]])
    t=p[ids];b=f[t['battle']]
    assert (b['policy']==v.number('policy','P0')).all()
    assert set(b['seed'])<=set(obj(X/'design/partition.json.gz')['roles']['fresh'])
    sources={'P0':read(POLICY)['b40'],**{k:r['ckpt'] for k,r in read(JOB/'training/cold.json')['models'].items()}}
    rows=sha256(ids.astype('<i8').tobytes()).hexdigest()
    plan=dict(catalog=pin(v.path),sources=sources,identity='P0 fresh dev all act 2 hard C',rows=rows,
              measures='Y RMSE, MAE, bias and death calibration, equal tier paired RMSE difference',
              evaluation='post hoc, no selection, one rollout per classical MC label',
              bootstrap=[20261218,5000],code=sha(HERE/'rp_cases.py'))
    lock=X/'accept/fresh-dev-plan.json'
    if not lock.exists():put(lock,plan)
    assert read(lock)==plan
    net=setup()
    with torch.no_grad():
        models=[cold(net,r) for r in sources.values()]
        pred=[]
        for z in range(0,len(ids),256):
            idx=ids[z:z+256];args,loss=v.torch_batch(idx,'cuda')
            assert np.array_equal(loss.cpu().numpy(),p['h'][idx]-p['y'][idx])
            pred.append(torch.stack([m(*args) for m in models],1).cpu().numpy())
    yhat=t['h'][:,None]-np.concatenate(pred)
    assert yhat.shape==(len(t),3) and np.isfinite(yhat).all()
    cpu=scorers();error=0
    for pos in np.linspace(0,len(ids)-1,48,dtype=int):
        pub,deck=v.public(ids[pos])
        values=np.array([m.values([pub],deck)[0] for m in cpu.values()])
        error=max(error,float(np.max(abs(values-yhat[pos]))))
    assert error<.0005,error
    residual=yhat-t['y'][:,None];stats=[];comparisons=[]
    ii=np.arange(len(ids));offset=ids-b['off'];last=t['next']==-1
    masks={'every':ii>=0,'first':offset==0,'last':last,'not-last':~last}
    for phase,take in masks.items():
        for g in TIERS:
            mask=take&(b['group']==v.number('group',g))
            for i,n in enumerate(sources):
                d=residual[mask,i]
                stats.append(dict(phase=phase,room=g,model=n,families=len(np.unique(b['seed'][mask])),
                 fights=len(np.unique(t['battle'][mask])),C=len(d),RMSE=np.sqrt(np.mean(d*d)),
                 MAE=np.mean(abs(d)),bias=d.mean(),death_pred=yhat[mask&(t['y']==0),i].mean()))
    # Equal weight per room. Resample ancestors including all their observations in both strata.
    family,ix=np.unique(b['seed'],return_inverse=True)
    bins=[]
    for room in TIERS:
        mask=b['group']==v.number('group',room)
        vals=np.zeros((len(family),4));np.add.at(vals,ix[mask],np.c_[np.ones(mask.sum()),residual[mask]**2])
        bins.append(vals)
    cube=np.stack(bins,axis=1)
    def balanced(u):return np.sqrt((u[...,1:]/u[...,:1]).mean(axis=-2))
    estimate=balanced(cube.sum(0))
    rng=np.random.default_rng(20261218)
    draws=np.vstack([balanced(cube[rng.integers(len(family),size=(50,len(family)))].sum(1)) for z in range(100)])
    names=list(sources)
    for a,c in ((0,1),(0,2),(1,2)):
        lo,hi=np.percentile(draws[:,c]-draws[:,a],[2.5,97.5])
        comparisons.append(dict(before=names[a],after=names[c],before_rmse=estimate[a],after_rmse=estimate[c],
                         change=estimate[c]-estimate[a],lo=lo,hi=hi))
    dest=X/'accept'/'fresh-dev.npz'
    if not dest.exists():put_np(dest,ids=ids,yhat=yhat)
    with np.load(dest) as f:
        assert np.array_equal(f['ids'],ids) and np.allclose(f['yhat'],yhat,rtol=0,atol=.00001)
    table('fresh-dev.csv',stats);table('fresh-dev-paired.csv',comparisons)
    emit('fresh-dev.json',dict(plan=pin(lock),predictions=pin(dest),families=len(family),
          C=len(t),fights=len(np.unique(t['battle'])),cpu_gpu_abs_max=error,checks=48))
    print(error,len(family),estimate,comparisons[-1],flush=True)

if __name__=='__main__':report()
