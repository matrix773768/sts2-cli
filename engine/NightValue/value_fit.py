"""Continue training the original C-value network on settlements under A32 only."""

import time
from collections import defaultdict
from functools import lru_cache

import numpy as np
import torch

from contract import ASSET, CONFIRM, OUT, WEIGHTS, bindings, freeze, read, sha, write
from h_runtime import p
from fv_learning import error_summary, pad_lists, save_checkpoint
from fv_model import Inventory, card_table


class EncodedInventory(Inventory):
    def __init__(self):
        super().__init__()
        self.cached=lru_cache(maxsize=40000)(super().entity)

    def entity(self,g,zone,k,details,v):
        return self.cached(g,zone,k,details,tuple(v))


def load(manifest,inv,limit):
    rows=[];labels=[];meta=[];worlds=set();fights=0
    for i,part in enumerate(manifest['files']):
        file=ASSET/part['data']['path']
        assert part['verified'] and part['value']==manifest['value'] and sha(file)==part['data']['sha256']
        for w in read(file):
            cards=card_table(w['cards'])
            for f in w['settled']:
                worlds.add(w['world']);fights+=1
                for _,b in f['cs']:
                    rows.append(inv.board(b,f['deck'],cards))
                    labels.append(b['hp']-f['hp'])
                    meta.append((w['world'],f['room'],f['enc'],b['round'],b['hp'],len(f['deck'])))
                if fights==limit:return torch.from_numpy(pad_lists(rows)),torch.tensor(labels,dtype=torch.float32),meta,fights,worlds
        if i%128==0:print('V arrays',manifest['split'],i,fights,flush=True)
    assert fights==limit


def arrays(n,dev):
    manifests=[OUT/f'v-v_train-{n}.json',OUT/f'v-v_dev-{dev}.json']
    pins={x.name:sha(x) for x in manifests}
    file=WEIGHTS/f'v-arrays-{n}-{dev}.pt'
    if file.exists():
        data=torch.load(file,weights_only=False,map_location='cpu',mmap=True)
        assert data['sources']==pins
        return data
    tr,de=map(read,manifests)
    assert tr['complete'] and de['complete'] and tr['value']==de['value']
    inv=EncodedInventory()
    train=load(tr,inv,n)
    held=load(de,inv,dev)
    assert train[-1].isdisjoint(held[-1])
    table=torch.as_tensor(np.asarray(inv.table,np.float32))
    groups=int(table[:,0].max().item())+1
    data=dict(train=train,dev=held,table=table,groups=groups,sources=pins)
    save_checkpoint(file,data)
    return data


@torch.inference_mode()
def evaluate(net,table,groups,panel):
    estimates=torch.cat([net(table,x,groups) for x in panel[0].split(384)]).numpy()
    # Store signed bias in terminal HP units, where W = current HP minus net loss.
    err=panel[1].numpy()-estimates
    out={'all':error_summary(err)}
    strata=defaultdict(list)
    for i,(seed,room,enc,_,_,_) in enumerate(panel[2]):
        strata[room if room in ('Elite','Boss') else 'ordinary'].append(i)
    for name,positions in strata.items():out[name]=error_summary(err[positions])
    return out


def fit(n,dev,steps):
    start=time.perf_counter()
    torch.set_num_threads(4)
    data=arrays(n,dev)
    panel=data['train'];hold=data['dev'];tab=data['table'];groups=data['groups']
    frozen=freeze()['assets']['value']
    net=p.wire.Score().model
    net.load_state_dict(torch.load(ASSET/frozen['path'],map_location='cpu',weights_only=False)['model'])
    opt=torch.optim.AdamW(net.parameters(),lr=.00035,weight_decay=.01)
    gen=np.random.default_rng(12082)
    label=dict(n=n,dev=dev,data=data['sources'],frozen=frozen,teacher='A32',lr=.00035,seed=12082,batch=160)
    latest=WEIGHTS/f'v-{n}-latest.pt'
    marks=(2048,4096,8192,12288,16384)
    seen=np.zeros(len(panel[1]),bool)
    first=0
    records=[]
    best=None
    if latest.exists():
        prior=torch.load(latest,weights_only=False,map_location='cpu')
        assert prior['identity']==label
        seen=prior['seen'];first=prior['step'];best=prior['best'];records=prior['curve']
        net.load_state_dict(prior['model'])
        opt.load_state_dict(prior['opt'])
        gen.bit_generator.state=prior['rng']
    if first>steps:
        raise ValueError('Requested updates precede the latest checkpoint')
    def publish(step,train_s,wall):
        write(OUT/f'v-fit-{n}.json',dict(identity=label,curve=records,best=best,latest=bindings(latest),
              total_steps=step,C=len(panel[1]),worlds=len(panel[-1]),dev_C=len(hold[1]),dev_worlds=len(hold[-1]),
              train_s=train_s,wall=wall,complete=step==steps,num_params=sum(x.numel() for x in net.parameters())))
    if first==steps and first>0:
        timing=prior.get('timing',{'train_s':0.,'wall':records[-1]['elapsed']})
        publish(first,**timing)
        return
    if not records:
        baseline=evaluate(net,tab,groups,hold)
        records.append(dict(step=0,dev=baseline))
        best=dict(step=0,dev=baseline,weight=frozen)
    fit_begin=time.perf_counter()
    losses=[]
    for step in range(first+1,steps+1):
        idx=gen.integers(len(panel[1]),size=160)
        seen[idx]=True
        loss=(net(tab,panel[0][idx],groups)-panel[1][idx]).square().mean()
        opt.zero_grad(set_to_none=True)
        loss.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),10.);opt.step()
        losses.append(float(loss.detach()))
        if step%512 and step!=steps:continue
        metric=evaluate(net,tab,groups,hold)
        records.append(dict(step=step,dev=metric,train_rmse=float(np.mean(losses)**.5),
                            C_presentations=step*160,C_unique=int(seen.sum()),elapsed=time.perf_counter()-start))
        losses.clear()
        final=dict(step=step,model=net.state_dict(),identity=label)
        if metric['all']['rmse']<best['dev']['all']['rmse']:
            pin=WEIGHTS/f'v-{n}-at-{step}.pt';save_checkpoint(pin,final)
            best=dict(step=step,dev=metric,weight=bindings(pin))
        if step in marks:
            save_checkpoint(WEIGHTS/f'v-{n}-step-{step}.pt',final)
        timing=dict(train_s=time.perf_counter()-fit_begin,wall=time.perf_counter()-start)
        save_checkpoint(latest,dict(final,best=best,seen=seen,opt=opt.state_dict(),rng=gen.bit_generator.state,
                                    curve=records,timing=timing))
        publish(step,**timing)
        print('V',n,step,round(metric['all']['rmse'],4),round(time.perf_counter()-start,1),flush=True)
        if time.time()>CONFIRM-75:break
