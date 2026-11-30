"""Synchronous 768-row PPO with shuffled 384-row optimizer steps."""
from collections import defaultdict
from time import perf_counter as clock

import torch

from packed import typed, collate, Corpus
from verify_capacity import FORMS


def update(net,opt,data,micro, audit=None, packed=True, unique_bags=False):
    assert len(data)==768 and micro in (32,64,128,192,384)
    times=defaultdict(float)
    start=clock()
    views=typed([d[1] for d in data],FORMS,net.mode!="A2")
    corpus=Corpus(views,net.mode,unique_bags) if packed else None
    times["prepare"]=clock()-start
    ix,old,val,adv=[torch.tensor([d[k] for d in data]) for k in (4,5,6,8)]
    target=val+adv
    adv=(adv-adv.mean())/adv.std().clamp_min(1e-6)

    def forward(ids):
        t=clock()
        d=corpus.select(ids) if corpus is not None else collate([views[j] for j in ids.tolist()],net.mode)
        indices=ix[ids]+d["menu_norm"].flatten().long().cumsum(0)-d["menu_norm"].flatten().long()
        times["collate"]+=clock()-t
        _,lp,v,_=net(d)
        en=torch.zeros(len(ids)).index_add_(0,d["action_owner"],-lp.exp()*lp)
        if audit is not None and not net.training:
            audit["policy"].append(lp.detach().clone())
            audit["values"].append(v.detach().clone())
        return lp[indices],v[:,0],en

    net.eval()
    start=clock()
    parity=0.
    with torch.no_grad():
        for ids in torch.arange(len(data)).split(micro):
            lp,v,_=forward(ids)
            parity=max(parity,(lp-old[ids]).abs().max().item(),(v-val[ids]).abs().max().item())
    times["behavior_including_collate"]=clock()-start
    assert parity<4e-5,parity
    net.train()
    stats=[]
    for _ in range(2):
        for mb in torch.randperm(len(data)).split(384):
            opt.zero_grad(set_to_none=True)
            for ids in mb.split(micro):
                t=clock()
                lp,v,en=forward(ids)
                lr=lp-old[ids]
                ratio=lr.exp()
                pg=-torch.minimum(ratio*adv[ids],ratio.clamp(.8,1.2)*adv[ids])
                mse=(v-target[ids]).square()
                loss=(pg+.5*mse-.006*en).sum()/len(mb)
                times["forward_loss_including_collate"]+=clock()-t
                t=clock()
                loss.backward()
                times["backward"]+=clock()-t
                stats.append(torch.stack([x.detach().sum() for x in (pg,mse,en,ratio-1-lr)]))
            if audit is not None:
                audit["grad"].append(torch.cat([p.grad.flatten() for p in net.parameters() if p.grad is not None]))
            t=clock()
            torch.nn.utils.clip_grad_norm_(net.parameters(),.7,error_if_nonfinite=True)
            times["clip"]+=clock()-t
            t=clock()
            opt.step()
            times["adam"]+=clock()-t
    metrics=dict(zip(("policy","value_mse","entropy","kl"),(torch.stack(stats).sum(0)/1536).tolist()))
    return dict(**metrics,parity=parity,seconds=times)
