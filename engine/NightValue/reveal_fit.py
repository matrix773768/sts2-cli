"""Fit R on actual paired HP differences and select a fixed deployment threshold."""

import time
from collections import defaultdict
from statistics import mean

import numpy as np
import torch

from contract import ASSET, CONFIRM, OUT, RAW, SPLITS, WEIGHTS, bindings, freeze_file, read, sha, write

from reveal_net import Predictor, RevealNet, encode
from fv_learning import error_summary, save_checkpoint
from fv_panel import clustered
from reveal_data import corpus_receipt

THRESHOLDS=(0.,.5,1.5,3.)


def receipt(part,n):
    return read(OUT/f'r-label-{part}-{n}.json')


def positions(r,n):
    return [np.flatnonzero(r==i) for i in range(n)]


@torch.inference_mode()
def infer(model,data):
    table,groups,facts,y,_=data
    out=[]
    for ix in torch.arange(len(y)).split(256):
        out.append(model(table,groups,*(a[ix] for a in facts)))
    return torch.cat(out).numpy()


def measurements(roots,arr,targets,ri):
    valid=np.isfinite(targets)
    if not valid.any():return {}
    measures=error_summary(arr[valid]-targets[valid])
    which=valid&(targets!=0.)
    measures['direction']=float(np.mean((arr[which]*targets[which]>0))) if which.any() else None
    strata=defaultdict(list)
    categories={}
    for i,r in enumerate(roots):
        for j,a in zip(ri[i],r['chosen'],strict=True):
            categories[j]=a['category']
            if valid[j]:strata[a['category']].append(j)
    for key,ids in [('all_card', [i for i in categories if valid[i] and not categories[i].startswith(('end_turn','potion','other'))]),
                    ('all_end_turn',[i for i in categories if valid[i] and categories[i].startswith('end_turn')])]:
        if ids:strata[key]=ids
    measures['strata']={}
    for k,ix in strata.items():
        xx=arr[ix];yy=targets[ix];ss=yy!=0
        measures['strata'][k]=dict(error_summary(xx-yy),true_gap=float(yy.mean()),positive=int((yy>0).sum()),
                                   direction=float((xx[ss]*yy[ss]>0).mean()) if ss.any() else None)
    summary={}
    for th in THRESHOLDS:
        effects=[];worlds=[];suggested=0;regrets=[];positive=0;negative=0;taken=defaultdict(list)
        for r,ids in zip(roots,ri,strict=True):
            if not valid[ids].all():continue
            idx=ids[np.argmax(arr[ids])]
            active=arr[idx]>th
            v=float(targets[idx]) if active else 0.
            if active:
                suggested+=1;positive+=v>0;negative+=v<0
                taken[categories[idx]].append(v)
            effects.append(v);worlds.append(r['job']['seed'])
            regrets.append(max(0.,float(targets[ids].max()))-v)
        if effects:
            summary[str(th)]=dict(pick=clustered(worlds,effects),regret=mean(regrets),interventions=suggested,
                                  roots=len(effects),positive=positive,negative=negative,
                                  mechanism={name:{'n':len(gaps),'mean_hp':mean(gaps)} for name,gaps in taken.items()})
    measures['thresholds']=summary
    return measures


def fit(n,d,steps):
    torch.set_num_threads(4)
    tr=receipt('r_train',n)
    dv=receipt('r_dev',d)
    assert tr['engine']==dv['engine']
    roots=corpus_receipt(tr,compact=True)
    validation=corpus_receipt(dv,compact=True)
    assert {r['job']['seed'] for r in roots}.isdisjoint(r['job']['seed'] for r in validation)
    assert len(roots)>=max(24,int(.85*n)) and len(validation)>=24
    identity=dict(train=tr['index'],dev=dv['index'],teacher=tr['engine'],K=tr['primary'],batch=64,seed=12108,lr=.0004,
                  select='dev best MSE plus 0.4 times observed regret at threshold 0',
                  threshold='maximize dev point gain with >=5 interventions; ties toward higher threshold')
    T,G,X,Y,which=encode(roots)
    val=encode(validation)
    cases=positions(which,len(roots))
    vp=positions(val[-1],len(validation))
    torch.manual_seed(12108)
    net=RevealNet()
    opt=torch.optim.AdamW(net.parameters(),lr=.0004)
    sampler=np.random.default_rng(12108)
    seen=np.zeros(len(roots),bool)
    recent=[]
    curve=[]
    best=float('inf')
    chosen=None
    first=0
    start=time.perf_counter()
    latest=WEIGHTS/f'r-{n}-latest.pt'
    if latest.exists():
        old=torch.load(latest,map_location='cpu',weights_only=False)
        assert old['identity']==identity
        curve=old['curve'];first=old['step'];seen=old['seen'];best=old['best'];chosen=old['chosen']
        net.load_state_dict(old['model']);opt.load_state_dict(old['opt']);sampler.bit_generator.state=old['sampler']
    if first>steps:
        raise ValueError('Requested updates precede the latest checkpoint')
    def publish(step):
        report=dict(n=len(roots),source_worlds=len({r['job']['seed'] for r in roots}),alternatives=len(Y),
                    dev_roots=len(validation),identity=identity,curve=curve,selected=chosen,latest=bindings(latest),
                    parameters=sum(x.numel() for x in net.parameters()),complete=step==steps)
        write(OUT/f'r-fit-{n}.json',report)
    if first==steps and first>0:
        publish(first)
        return
    presented=sum(x.get('presented',0) for x in curve[-1:]) if curve else 0
    if not curve:
        original=infer(net,val)
        curve.append(dict(step=0,dev=measurements(validation,original,val[3].numpy(),vp)))
    for step in range(first+1,steps+1):
        ix=sampler.integers(0,len(roots),64)
        seen[ix]=True
        batch=[cases[i] for i in ix]
        idx=np.concatenate(batch)
        weights=torch.tensor([1/len(xs) for xs in batch for _ in xs],dtype=torch.float32)
        est=net(T,G,*(x[idx] for x in X))
        loss=((est-Y[idx]).square()*weights).sum()/(64*64)
        opt.zero_grad(set_to_none=True);loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(),6.);opt.step()
        recent.append(float(loss.detach()))
        presented+=len(idx)
        if step%256 and step!=steps:continue
        pred=infer(net,val)
        dev=measurements(validation,pred,val[3].numpy(),vp)
        objective=dev['rmse']+.4*dev['thresholds']['0.0']['regret']
        row=dict(step=step,dev=dev,train_rmse=float(np.mean(recent)**.5*8),elapsed=time.perf_counter()-start,
                 presented=presented,root_presentations=step*64,unique_roots=int(seen.sum()),criterion=objective)
        curve.append(row);recent.clear()
        checkpoint=dict(step=step,model=net.state_dict(),identity=identity)
        if objective<best:
            best=objective
            where=WEIGHTS/f'r-{n}-at-{step}.pt';save_checkpoint(where,checkpoint)
            tested={float(k):v for k,v in dev['thresholds'].items() if v['interventions']>=5}
            threshold=max(tested,key=lambda x:(tested[x]['pick']['mean'],x)) if tested else 3.
            chosen=dict(step=step,threshold=threshold,weight=bindings(where),dev=dev,score=objective)
        save_checkpoint(latest,dict(checkpoint,seen=seen,opt=opt.state_dict(),sampler=sampler.bit_generator.state,
                                      curve=curve,best=best,chosen=chosen))
        publish(step)
        print('R',n,step,round(dev['rmse'],3),'choice',chosen['threshold'],round(row['elapsed'],2),flush=True)
        if time.time()>CONFIRM-75:break


def load_predictor(pin):
    where=ASSET/pin['path']
    assert sha(where)==pin['sha256']
    cp=torch.load(where,map_location='cpu',weights_only=False)
    net=RevealNet();net.load_state_dict(cp['model'])
    return Predictor(net)


def seal_offline(n):
    assert not (OUT/f'r-label-r_offline-{n}.json').exists()
    models={p.stem.split('-')[-1]:read(p)['selected'] for p in sorted(OUT.glob('r-fit-*.json')) if read(p)['complete']}
    return freeze_file('r-offline-scale-seal.json',dict(models={k:{x:v[x] for x in ('weight','threshold','step')}
                       for k,v in models.items()},sources=SPLITS['r_offline'],n=n,
                       role='Offline paired-value diagnostics only; the live admission seal is separate.'))


def standalone(n):
    closing=read(OUT/'confirmation-seal.json')
    row=closing['modules']['R']
    data=receipt('r_offline',n)
    roots=corpus_receipt(data)
    net=load_predictor(row['weight']).model
    batch=encode(roots)
    values=infer(net,batch)
    pos=positions(batch[-1],len(roots))
    replay=[]
    for r in roots:
        old=r['outcomes']['reference']
        ids=[str(i) for i in range(data['primary'],data['primary']+data['repeat'])]
        for a in r['chosen']:
            w=r['outcomes'][str(a['action'])]
            if all(w[i]['status']==old[i]['status']=='verified' for i in ids):
                replay.append(mean(w[i]['hp']-old[i]['hp'] for i in ids))
            else:replay.append(float('nan'))
    primary_choice=[values]
    scale={}
    frozen=read(OUT/'r-offline-scale-seal.json')
    assert n==frozen['n']
    secondary=np.array(replay)
    groups=[]
    for size,current in frozen['models'].items():
        estimate=values if current['weight']==row['weight'] else infer(load_predictor(current['weight']).model,batch)
        primary_choice.append(estimate)
        scale[size]=dict(threshold=current['threshold'],primary=measurements(roots,estimate,batch[3].numpy(),pos),
                         repeat=measurements(roots,estimate,secondary,pos))
        effects={}
        for i,ps in enumerate(pos):
            if not np.isfinite(secondary[ps]).all():continue
            ch=ps[np.argmax(estimate[ps])]
            effects[i]=float(secondary[ch]) if estimate[ch]>current['threshold'] else 0.
        groups.append((size,effects))
    differences={}
    for i,(base,old) in enumerate(groups):
        for new,next_values in groups[i+1:]:
            assert old.keys()==next_values.keys()
            differences[new+'-'+base]=clustered([roots[j]['job']['seed'] for j in old],
                                                  [next_values[j]-value for j,value in old.items()])
    raw=RAW/'r-independent-offline.json.gz'
    write(raw,dict(values=values.tolist(),scale_values={k:x.tolist() for k,x in zip(frozen['models'],primary_choice[1:],strict=True)},
                   primary=batch[3].tolist(),repeat=[x if np.isfinite(x) else None for x in replay]))
    primary=batch[3].numpy();repeat=np.array(replay);ok=np.isfinite(repeat)
    path=ASSET/row['weight']['path']
    assert sha(path)==row['weight']['sha256']
    identity=torch.load(path,map_location='cpu',weights_only=False)['identity']
    train=corpus_receipt({'index':identity['train']},compact=True)
    assert {r['job']['seed'] for r in roots}.isdisjoint(r['job']['seed'] for r in train)
    by_class=defaultdict(list)
    for root in train:
        for a in root['chosen']:
            by_class[a['category']].append(root['targets'][str(a['action'])])
    means={k:mean(v) for k,v in by_class.items()}
    prior=mean(x for v in by_class.values() for x in v)
    baseline=np.array([means.get(a['category'],prior) for r in roots for a in r['chosen']])
    write(OUT/'r-independent-offline.json',dict(roots=len(roots),teacher=data['engine'],actual_choice=row['threshold'],
          primary=measurements(roots,values,primary,pos),repeat=measurements(roots,values,repeat,pos),
          noise=error_summary(primary[ok]-repeat[ok]),baseline_zero=error_summary(repeat[ok]) if ok.any() else None,
          mechanism_prior=means,mechanism_only=measurements(roots,baseline,repeat,pos),
          scale=scale,paired_scale_repeat=differences,trace=bindings(raw),release=data['index']))
