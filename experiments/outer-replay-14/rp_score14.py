"""All original and EMA snapshots cold-scored, after development-only stopping was locked."""
from inference14 import *
from trajectory14 import FIT,POINTS
import csv
def choices(z):
    if z.shape[-1]==4:return z.argmin(-1)[...,None]
    assert z.shape[-1]==84
    u=z.reshape(-1,84)
    ids=np.arange(len(u))
    a=u[:,:4].argmin(1)
    b=a*4+u[:,4:20].reshape(-1,4,4)[ids,a].argmin(1)
    g=b*4+u[:,20:].reshape(-1,16,4)[ids,b].argmin(1)
    return np.stack([u[:,20:].argmin(1),g],-1).reshape(*z.shape[:-1],2)
def run():
    safe()
    cfg=read(LOCK14)
    seal=read(JOB/'selection.json')
    assert seal['protocol']==sha(LOCK14) and seal['stopping']==sha(RES/'stopping.csv')
    assert len(seal['runs'])==len(cfg['runs'])
    credit=now().isoformat()
    assert credit>seal['time']
    r.configure('cpu')
    packs=eval_packs()
    optional=read(RES/'lookback.json')['panels']
    other=[]
    for q in optional:
        p=CACHE/('old'+str(q['key'])+'.pt')
        assert q['sha']==sha(p)
        other.append(restore(torch.load(p,weights_only=True,map_location='cpu'))[0])
    groups=[[],[]];old=[[],[]]
    curves=[];runs=[];stamps=[];history=[];steps=[];rates=[]
    for u,(ref,expected) in enumerate(zip(seal['runs'],cfg['runs'],strict=True)):
        safe()
        t=time.perf_counter()
        root=open_pin(ref).parent
        info=fast(open_pin(ref));meta=info['meta']
        pool,seed,arm=expected
        assert [meta['pool'],meta['seed'],info['arm']]==expected
        assert info['protocol']==sha(LOCK14) and sha(root/'steps.npz')==info['trace']
        assert root==FIT/pool/(str(seed)+'-'+arm)
        assert [x['step'] for x in info['checks']]==POINTS
        with np.load(root/'steps.npz',allow_pickle=False) as x:
            steps.append(x['objective']);rates.append(x['rates'])
        net=r.load(seed)
        assert r.fingerprint9(net)==info['initial']
        result=[[],[]]
        runs.append(dict(run=u,pool=pool,seed=seed,arm=arm,initial=info['initial'],wall=info['wall'],
             peak=info['peak'],clipped=info['clipped'],skipped=info['skipped'],nonfinite=info['nonfinite'],
             clipped_fraction=info['clipped']/4499,grad_mean=float(steps[-1][:,3].mean()),grad_max=float(steps[-1][:,3].max()),
             summary=ref['sha256'],trace=info['trace'],**{k:v for k,v in meta.items() if k not in ('pool','seed')}))
        for match in info['old']:
            history.append(dict(run=u,**match))
        for check in info['checks']:
            step=check['step']
            p=root/(str(step)+'.pt')
            assert sha(p)==check['file']
            state=torch.load(p,weights_only=True,map_location='cpu')
            assert state['meta']==meta and state['t']==step and state['decay']==(arm=='B')
            stamps.append(dict(run=u,step=step,path=p.relative_to(JOB).as_posix(),bytes=p.stat().st_size,sha256=check['file']))
            for i,field in enumerate(['net','ema']):
                obs=check['observations'][i]
                label=('AC' if arm=='A' else 'BD')[i]
                net.load_state_dict(state[field])
                assert r.fingerprint9(net)==obs['weight']
                values=predictions(net,packs)
                for j,z in enumerate(values):result[j].append(z)
                if step==4499 and pool in ['full','half']:
                    for j,pack in enumerate(other):
                        raw=r.pred(net,pack).reshape(-1,2,(4,84)[j])
                        old[j].append(raw.astype('<f4'))
                curves.append(dict(run=u,pool=pool,seed=seed,group=label,step=step,train=obs['train']['mse'],
                    train_bias=obs['train']['bias'],dev=obs['dev']['mse'],dev_bias=obs['dev']['bias'],
                    gradient=check['gradient'],clipped=check['clip'],updates=check['updates'],wall=check['at'],
                    lr_encoder=check['lr'][0],lr_other=check['lr'][1],weight=obs['weight']))
        for j,items in enumerate(result):groups[j].append(np.array(items).reshape(9,2,*items[0].shape))
        print('scored',u,expected,round(time.perf_counter()-t,1),flush=True)
    for i,key in enumerate(['held','transfer']):
        z=np.stack(groups[i]);a=np.array(old[i]).reshape(-1,2,*old[i][0].shape)
        with np.load(LAST/(key+'.npz'),allow_pickle=False) as prior:
            for u,(pool,seed,arm) in enumerate(cfg['runs']):
                j=r.RUNS.index(seed)
                for pos in [0,1]:assert np.array_equal(z[u,0,pos],prior['pred'][:,4,j])
                if arm=='A':assert np.array_equal(z[u,-1,0],prior['pred'][:,3 if pool=='full' else 2,j])
            array(key+'.npz',dict(pred=z,action=choices(z).astype('uint8'),world=prior['world'],step=np.array(POINTS)))
        array('rp12_'+key+'.npz',dict(pred=a,action=choices(a).astype('uint8')))
    array('updates.npz',dict(trace=np.stack(steps),rates=np.stack(rates)))
    table('curve.csv',curves);table('fits.csv',runs);table('snapshots.csv',stamps);table('old_weights.csv',history)
    put(JOB/'scores.json',dict(start=credit,end=now().isoformat(),selection=sha(JOB/'selection.json'),
             outputs={p.name:sha(p) for p in RES.glob('*.npz')}))
if __name__=='__main__':run()
