"""Paired absolute and centered candidate supervision on the frozen REP-12F residuals."""

import sys
import time
import copy
from statistics import mean

import numpy as np
import torch

from rg_contract import ARMS, ASSET, OUT, PREV, RESERVE, WEIGHTS, bindings, read, seal, sha, write
from rg_runtime import p
from fv_learning import error_summary, prediction, save_checkpoint
from fv_model import Residual
from objectives import diagnostics, make_menus, menu_losses, menu_prediction, verify_objective
from rg_produce import load_menus

NAT_BATCH=96
MENU_BATCH=20
SEED=12070
LR=.00008
MAIN_STEPS=2048
PILOT_STEPS=192


def natural_cache(which):
    pin=read(OUT/f'{which}-encoding.json')['artifact']
    path=ASSET/pin['path']
    assert sha(path)==pin['sha256']
    return torch.load(path,weights_only=False,map_location='cpu',mmap=True),pin


def weights(arm,pin):
    file=ASSET/pin['path']
    assert sha(file)==pin['sha256']
    state=torch.load(file,weights_only=False,map_location='cpu')
    model=Residual()
    model.load_state_dict(state['model'])
    return model


def selection_score(natural,menu):
    return menu['regret']+.15*menu['gap_rmse']+.075*natural['rmse']


def plan(mode):
    if mode=='pilot':
        return ({f'{family}{v}':(1.,v) for v in (.25,1.,4.) for family in ('B','C')},PILOT_STEPS,SEED)
    z=read(OUT/'loss-choice.json')['lambda']
    if mode=='zero':
        return ({'B1':(1.,z),'C1':(1.,z)},MAIN_STEPS,SEED)
    return ({'BN':(0.,0.),'CN':(0.,0.),'B0':(1.,0.),'B1':(1.,z),'C0':(1.,0.),'C1':(1.,z)},
             MAIN_STEPS,SEED if mode=='main' else SEED+1)


def step_losses(model,family,table,groups,natural,menu,ni,mi,eta,relative):
    pred=model(table,natural.indices[ni],groups,*(x[ni] for x in natural.contexts[family]))
    e=(natural.old[ni]+pred-natural.targets[ni])/8
    nat=e.square().mean()
    if not eta and not relative:
        return nat,None,None,nat
    score=menu.forward(model,table,groups,family,mi)
    a,r=menu_losses(score/8,menu.targets[mi]/8,menu.valid[mi])
    return nat,a,r,nat+eta*a+relative*r


def fit(mode):
    assert mode in ('pilot','main','repeat','zero')
    torch.set_num_threads(4)
    objective=verify_objective()
    started=time.perf_counter()
    atoms,total,seed=plan(mode)
    specification=dict(arms=atoms,seed=seed,steps=total,natural_batch=NAT_BATCH,menu_batch=MENU_BATCH,
        lr=LR,weight_decay=.01,order='same independent natural-C and uniform-menu stream',
        initialization='shared zero output' if mode=='zero' else 'matched frozen F within family',
        validation='observed regret + 0.15 * gap RMSE + 0.075 * natural RMSE',
        milestone='pilot 96/192; main 128/256/512/768/1024/1536/2048, update zero audit only',
        objective_check=objective)
    seal(f'fit-plan-{mode}.json',specification)
    source,pin=natural_cache('natural')
    train=source['panels']['train']
    dev=source['panels']['dev']
    inv=source['inventory']
    training_partition='preview' if mode=='pilot' else 'train'
    stats={k:read(OUT/f'labels-{k}.json') for k in (training_partition,'dev')}
    root_rows=load_menus(training_partition,compact=True)
    mtrain=make_menus(root_rows,inv)
    mdev=make_menus(load_menus('dev',compact=True),inv)
    table=torch.as_tensor(np.asarray(inv.table,np.float32))
    groups=max(2,1+int(table[:,0].max().item()))
    frozen=read(PREV/'evaluation-seal.json')['weights']
    if mode=='zero':
        torch.manual_seed(seed)
        initial=Residual()
        models={a:copy.deepcopy(initial) for a in atoms}
    else:
        models={a:weights(a,frozen[a[0]]) for a in atoms}
    opt={a:torch.optim.AdamW(m.parameters(),lr=LR,weight_decay=.01) for a,m in models.items()}
    sig=dict(natural=pin,menus={k:v['index'] for k,v in stats.items()},source_weights=frozen,
             native=read(PREV/'build.json')['executable']['sha256'],plan=read(OUT/f'fit-plan-{mode}.json'))
    rng=np.random.default_rng(seed)
    seen_natural=np.zeros(len(train.targets),bool)
    seen_menus=np.zeros(len(mtrain.roots),bool)
    history=[]
    best={}
    latest=WEIGHTS/f'{mode}-latest.pt'
    start=0
    if latest.exists():
        state=torch.load(latest,weights_only=False,map_location='cpu')
        assert state['signature']==sig
        for arm in atoms:
            models[arm].load_state_dict(state['models'][arm])
            opt[arm].load_state_dict(state['optimizers'][arm])
        rng.bit_generator.state=state['sampler']
        seen_natural=state['seen_natural']
        seen_menus=state['seen_menus']
        start=state['step']
        history=state['history']
        best=state['selected']
    elif mode!='pilot':
        print('encoded menus',len(mtrain.roots),len(mdev.roots),'seconds',round(time.perf_counter()-started,2),flush=True)

    def validation():
        measures={}
        for label,model in models.items():
            nv=error_summary(prediction(model,label[0],dev,table,groups)-dev.targets.numpy())
            mv,_=diagnostics(menu_prediction(mdev,model,label[0],table,groups),mdev)
            measures[label]=dict(natural=nv,menu=mv,score=selection_score(nv,mv))
        return measures

    if not history:history.append(dict(step=0,dev=validation()))
    marks={96,192} if mode=='pilot' else {128,256,512,768,1024,1536,2048}
    losses={a:[] for a in atoms}
    for step in range(start+1,total+1):
        natix=rng.integers(0,len(train.targets),NAT_BATCH)
        menix=rng.integers(0,len(mtrain.roots),MENU_BATCH)
        seen_natural[natix]=True
        seen_menus[menix]=True
        ni,mi=torch.from_numpy(natix),torch.from_numpy(menix)
        for arm,(eta,rel) in atoms.items():
            model=models[arm]
            optimizer=opt[arm]
            optimizer.zero_grad(set_to_none=True)
            n,a,r,loss=step_losses(model,arm[0],table,groups,train,mtrain,ni,mi,eta,rel)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),7.)
            optimizer.step()
            losses[arm].append((float(n.detach()),0. if a is None else float(a.detach()),0. if r is None else float(r.detach())))
        if step not in marks:continue
        dev_metrics=validation()
        train_metrics={k:dict(zip(('natural','candidate','relative'),map(float,np.asarray(v).mean(axis=0)),strict=True))
                       for k,v in losses.items()}
        for values in losses.values():values.clear()
        report=dict(step=step,natural_presentations=step*NAT_BATCH,menu_presentations=step*MENU_BATCH,
                    unique_natural=int(seen_natural.sum()),unique_menus=int(seen_menus.sum()),
                    seconds=time.perf_counter()-started,train=train_metrics,dev=dev_metrics)
        history.append(report)
        for arm,model in models.items():
            if arm not in best or dev_metrics[arm]['score']<best[arm]['dev']['score']:
                path=WEIGHTS/f'{mode}-{arm}-best.pt'
                save_checkpoint(path,dict(arm=arm,model=model.state_dict(),step=step,signature=sig))
                best[arm]=dict(step=step,dev=dev_metrics[arm],weight=bindings(path))
        save_checkpoint(latest,dict(step=step,signature=sig,history=history,selected=best,
            models={k:m.state_dict() for k,m in models.items()},optimizers={k:o.state_dict() for k,o in opt.items()},
            sampler=rng.bit_generator.state,seen_natural=seen_natural,seen_menus=seen_menus))
        result=dict(signature=sig,selected=best,history=history,latest=bindings(latest),complete=step==total,
                    natural_C=len(train.targets),menu_roots=len(mtrain.roots),
                    menu_worlds=len({r['job']['seed'] for r in mtrain.roots}),parameters=sum(x.numel() for x in model.parameters()))
        write(OUT/f'fit-{mode}.json',result)
        print(mode,step,{k:round(v['score'],4) for k,v in dev_metrics.items()},round(report['seconds'],2),flush=True)
        if time.time()>RESERVE-55:break
    if mode=='pilot' and history[-1]['step']==total:
        estimate={str(x):mean(best[f'{a}{x}']['dev']['score'] for a in 'BC') for x in (.25,1.,4.)}
        chosen=float(min(estimate,key=estimate.get))
        seal('loss-choice.json',dict(eta=1,**{'lambda':chosen},pilot_mean_score=estimate,
            rule='minimum aggregate B/C development score over fixed pilot checkpoints; ties follow declared order'))


if __name__=='__main__':
    fit(sys.argv[1])
