"""Optional paired, readout-only fine-tuning on historical RP10 normal losses.
The only two trainable layers are V7's existing death and survivor-mean layers.
"""
from rp_roots11 import *
from rp_locks10 import configure,public8,load_bundle,Batch8,MODELS9
from rules11 import PATH,model_options,number
import torch
import numpy as np
from copy import deepcopy

FIT=dict(data='RP10 held N full average of A and B',layers=['death','loss'],steps=128,lr=.002,
    wd=.01,clip=2,device='cpu',optimizer='AdamW',batch='all 48 questions',seeds=list(RUNS),
    targets=['absolute','absolute+q'],scale='frozen RP10 scales.N from old training, minimum 20',
    checkpoint='final only; no selection')
WEIGHTS=JOB/'fit11.json.gz'
@torch.no_grad()
def features(net,db,items):
    atlas=fast(EIGHT/'results/corpus.json.gz')['meta']['atlas']
    builds={}
    for t in items:
        i=t['id']
        if i not in builds:
            builds[i]=[public8(endpoint(db[i],p),'N') for p in seq(3)]
    p=Batch8([(x,t['enemy']) for t in items for x in builds[t['id']]],atlas,'cpu',False)
    values=[]
    for j in torch.arange(len(p.items)).split(128):
        b,r,q=p.get(j)
        z,summary,resource=net.cache(b,r)
        term=net.encounter7(tuple(v[:,None] for v in q))+net.condition(resource)[:,None,:]
        values.append(net.read_build(z,summary,term)[:,0,:])
    return torch.cat(values).reshape(-1,64,48),p.h.reshape(-1,64)
def mean(net,x,h):
    death=net.death(x).squeeze(-1).sigmoid()
    return h*death+(1-death)*net.loss(x).squeeze(-1)*20.
def heads(net):
    return {k:v.detach().tolist() for k,v in net.state_dict().items() if k.split('.')[0] in FIT['layers']}
def load(seed):
    bundle=PR/f'weights-{seed}.npz'
    assert sha(bundle)==fast(PR/'manifest.json')[bundle.name]
    return load_bundle(bundle,MODELS9)['V7'].eval()
def historical():
    base=TEN/'results'
    def old(filename):
        assert sha(base/filename)==fast(base/'manifest.json')[filename]
        return fast(base/filename)
    panel=old('held.json.gz')
    items=panel['lock']['prediction']['allocation']
    assert len(items)==48
    labels={}
    for g in 'AB':
        for v in old('observations-'+g+'.json.gz')['blocks']:
            i,e,h=v['key']
            if h!=3:continue
            assert v['audit']['ok']
            w=np.full((64,8),np.nan)
            for chunk in v['shards']:
                if chunk['task']['depth']!=3:continue
                for row in chunk['rows']:
                    p=number(chunk['task']['moves'][row['a']])
                    assert np.isnan(w[p,row['k']])
                    w[p,row['k']]=row['net']
            assert np.isfinite(w).all()
            labels[g,i,e]=w.mean(1)
    y=np.stack([(labels['A',v['id'],v['enemy']]+labels['B',v['id'],v['enemy']])/2 for v in items])
    scales=old('scales.json')
    return panel,items,torch.Tensor(y),torch.Tensor([[scales[v['enemy']]['N']] for v in items])
def objective(err):
    q=err.reshape(-1,4,4,4)
    centered=torch.stack([q.mean(axes) for axes in ((2,3),(1,3),(1,2))],1)-err.mean(1)[:,None,None]
    assert centered.shape[1:]==(3,4)
    return err.square().mean(1).mean(),centered.square().mean((1,2)).mean()
def fit():
    configure('cpu')
    panel,items,y,scale=historical()
    models=[]
    for seed in RUNS:
        src=load(seed)
        x,h=features(src,panel['roots']['db'],items)
        pred=[v['values'][20:84] for v in panel['lock']['prediction']['results'] if v['arm']=='V7' and v['run']==seed]
        torch.testing.assert_close(mean(src,x,h),torch.Tensor(pred),atol=.0002,rtol=1.e-5)
        for j,name in enumerate(('Abs','AbsQ')):
            net=deepcopy(src).requires_grad_(False)
            params=[p for head in (net.death,net.loss) for p in head.requires_grad_(True).parameters()]
            assert heads(net)==heads(src)
            opt=torch.optim.AdamW(params,lr=FIT['lr'],weight_decay=FIT['wd'],foreach=False)
            trace=[]
            for it in range(FIT['steps']+1):
                a,b=objective((mean(net,x,h)-y)/scale)
                if it%32==0:trace.append([it,a.item(),b.item()])
                if it==FIT['steps']:break
                loss=a+j*b
                assert torch.isfinite(loss)
                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(params,FIT['clip'])
                opt.step()
            models.append(dict(run=seed,arm=name,heads=heads(net),trace=trace,base=sha(PR/f'weights-{seed}.npz')))
    return dict(plan=FIT,models=models,source=sha(TEN/'results/manifest.json'))
@torch.no_grad()
def predict(panel,prediction,weights=None):
    v=weights if weights is not None else fast(WEIGHTS)
    assert v['plan']==FIT
    items=prediction['allocation']
    out=[]
    for run in RUNS:
        net=load(run)
        x,h=features(net,panel['db'],items)
        for m in v['models']:
            if m['run']!=run:continue
            assert set(m['heads'])==set(heads(net))
            net.load_state_dict({k:torch.Tensor(t) for k,t in m['heads'].items()},strict=False)
            for t,z in zip(items,mean(net,x,h).tolist(),strict=True):
                out.append(dict(id=t['id'],enemy=t['enemy'],arm=m['arm'],run=run,values=z,choices=model_options(z)))
    return dict(weights=sig(v),results=out)
if __name__=='__main__':
    gate(300000000)
    assert not PLAN.exists() and not WEIGHTS.exists()
    gc.disable()
    d=fit()
    print([(m['arm'],m['run'],m['trace'][0],m['trace'][-1]) for m in d['models']],flush=True)
    print(put5(WEIGHTS,d))
