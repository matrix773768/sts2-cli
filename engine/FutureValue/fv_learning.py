"""Common supervised batch stream and checkpointed paired residual fitting."""

import copy
import hashlib
import os
import time
from collections import Counter
from dataclasses import dataclass
from statistics import mean

import numpy as np
import torch

from fv_contract import ASSET, MODELS, OUT, RESERVE, bindings, read, sha, write
from fv_data import packet_counts, unpack
from fv_model import Inventory, Residual, card_table, collate_context, encode_context
from fv_runtime import engine_stamp,p


PLAN={4096:384,16384:4096,65536:6144}
ARMS=('B','C')
BATCH=160
SEED=12060


def pad_lists(xs):
    length=max(map(len,xs))
    out=np.zeros((len(xs),length),np.int32)
    for i,x in enumerate(xs):out[i,:len(x)]=x
    return out


def join(chunks,vary=None):
    out=list(chunks[0].shape)
    out[0]=sum(x.shape[0] for x in chunks)
    if vary is not None:out[vary]=max(x.shape[vary] for x in chunks)
    values=np.zeros(out,chunks[0].dtype)
    offset=0
    for x in chunks:
        access=[slice(0,a) for a in x.shape]
        access[0]=slice(offset,offset+len(x))
        values[tuple(access)]=x
        offset+=len(x)
    return values


@dataclass
class Panel:
    indices: torch.Tensor
    targets: torch.Tensor
    hp: torch.Tensor
    metadata: list
    contexts: dict
    counts: dict
    source: dict
    old: torch.Tensor=None

    def to(self,device):
        self.indices=self.indices.to(device)
        self.targets=self.targets.to(device)
        self.hp=self.hp.to(device)
        self.contexts={k:tuple(t.to(device) for t in v) for k,v in self.contexts.items()}
        return self


def load_panel(split,limit,inventory):
    started=time.perf_counter()
    name=f'inventory-{split}-{limit or "all"}.json'
    index=read(OUT/name)['index']
    manifest=read(ASSET/index['path'])
    assert manifest['all_verified'] and manifest['exe']==engine_stamp()
    meta=[]
    counts=Counter()
    lists=[]
    labels=[]
    current_hp=[]
    batches={k:[] for k in ARMS}
    pending={k:[] for k in ARMS}
    seen_world=set()
    included=0

    def flush():
        for k in ARMS:
            batches[k].append(collate_context(pending[k]))
            pending[k].clear()

    for record in manifest['blocks']:
        input_path=ASSET/record['source']['path']
        data_path=ASSET/record['artifact']['path']
        assert sha(input_path)==record['source']['sha256'] and sha(data_path)==record['artifact']['sha256']
        source=read(input_path)
        collected=read(data_path)
        assert collected['native_verified'] and not collected['challenge'] and collected['source']==record['source']
        for world,mine in zip(source,collected['worlds'],strict=True):
            assert world['world']==mine['world']
            for f,packets in zip(world['settled'],mine['battles'],strict=True):
                if limit is not None and included>=limit:break
                included+=1
                seen_world.add(world['world'])
                cards=world['cards'];base_cards=card_table(cards)
                for (step,archived),packet in zip(f['cs'],packets,strict=True):
                    updated=packet.get('_base_update') or {}
                    board=unpack(archived,cards)|updated
                    compact=archived|{k:[cards.index(c) for c in row] for k,row in updated.items()}
                    indices=inventory.board(compact,f['deck'],base_cards)
                    lists.append(indices)
                    pending['B'].append(encode_context(board))
                    pending['C'].append(encode_context(board,packet))
                    labels.append(float(f['hp']));current_hp.append(float(board['hp']))
                    meta.append((world['world'],f['entry_step'],step,f['room'],f['enc'],board['round'],len(f['deck']),f['potions']))
                    packet_counts(board,packet,counts)
                    if len(pending['B'])==1024:flush()
            if limit is not None and included>=limit:break
        if limit is not None and included>=limit:break
    if pending['B']:flush()
    assert (limit is None or included==limit) and len(lists)>0
    counts.update(worlds=len(seen_world),battles=included)
    contexts={}
    for arm in ARMS:
        specs=(None,None,2,None,1,None)
        contexts[arm]=tuple(torch.from_numpy(join([c[i] for c in batches[arm]],spec)) for i,spec in enumerate(specs))
        batches[arm].clear()
    print('encoded',split,included,len(meta),'worlds',len(seen_world),'seconds',round(time.perf_counter()-started,2),flush=True)
    return Panel(torch.from_numpy(pad_lists(lists)),torch.as_tensor(labels,dtype=torch.float32),
                 torch.as_tensor(current_hp,dtype=torch.float32),meta,contexts,dict(counts),index)


def old_model(device):
    pin=read(OUT/'protocol.json')['frozen']['value']
    where=ASSET/pin['path']
    assert sha(where)==pin['sha256']
    base=p.wire.Score().model.to(device).eval()
    base.load_state_dict(torch.load(where,map_location=device,weights_only=False)['model'])
    for param in base.parameters():param.requires_grad_(False)
    return base


@torch.inference_mode()
def assign_old(panels,old,table,groups):
    for panel in panels:
        value=torch.cat([old(table,ids,groups) for ids in panel.indices.split(512)])
        panel.old=panel.hp-value


def error_summary(err):
    return dict(n=len(err),mae=float(np.abs(err).mean()),rmse=float(np.sqrt(np.square(err).mean())),bias=float(err.mean()))


@torch.inference_mode()
def prediction(model,arm,panel,table,groups):
    if arm=='A':return panel.old.cpu().numpy()
    result=[]
    for first in range(0,len(panel.targets),384):
        selection=slice(first,first+384)
        correction=model(table,panel.indices[selection],groups,*(x[selection] for x in panel.contexts[arm]))
        result.append(panel.old[selection]+correction)
    return torch.cat(result).cpu().numpy()


def save_checkpoint(path,record):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.writing')
    torch.save(record,temp)
    os.replace(temp,path)


def initialize(device):
    torch.manual_seed(SEED)
    state=Residual().to(device)
    return {'B':state,'C':copy.deepcopy(state)}


def fit(scale):
    started=time.perf_counter()
    if scale not in PLAN:raise ValueError(scale)
    torch.set_num_threads(4)
    torch.backends.cuda.matmul.allow_tf32=False
    device='cuda' if torch.cuda.is_available() else 'cpu'
    plan=dict(steps=PLAN,batch=BATCH,seed=SEED,lr=0.0007,weight_decay=.01,device=device,loss='Realized HP MSE / 64',
              learn='old weights frozen. Paired uniform C draws; B/C same width, same initial weights, same stop, same dev RMSE rule.')
    plan_path=OUT/'training-plan.json'
    if plan_path.exists():
        import json
        assert read(plan_path)==json.loads(json.dumps(plan))
    else:write(plan_path,plan)
    inv=Inventory()
    train=load_panel('train',scale,inv).to(device)
    dev=load_panel('dev',None,inv).to(device)
    assert {k[0] for k in train.metadata}.isdisjoint(k[0] for k in dev.metadata)
    table=torch.as_tensor(np.asarray(inv.table,np.float32),device=device)
    groups=max(2,1+int(table[:,0].max().item()))
    baseline=old_model(device)
    assign_old((train,dev),baseline,table,groups)
    del baseline
    rng=np.random.default_rng(SEED)
    nets=initialize(device)
    parameters=sum(p.numel() for p in nets['B'].parameters())
    optimizers={k:torch.optim.AdamW(net.parameters(),lr=.0007,weight_decay=.01) for k,net in nets.items()}
    initial=hashlib.sha256(b''.join(v.detach().cpu().numpy().tobytes() for v in nets['B'].state_dict().values())).hexdigest()
    for arm,net in nets.items():
        with torch.inference_mode():
            got=net(table,train.indices[:20],groups,*(x[:20] for x in train.contexts[arm]))
            assert torch.count_nonzero(got).item()==0
    signature=dict(train=train.source,dev=dev.source,native=engine_stamp(),initial=initial,parameters=parameters)
    seen=np.zeros(len(train.targets),bool)
    losses={k:[] for k in ARMS}
    history=[]
    selected={}
    paired=None
    latest=MODELS/f'n{scale}-latest.pt'
    first=0
    if latest.exists():
        saved=torch.load(latest,map_location=device,weights_only=False)
        assert saved['signature']==signature
        first=saved['step'];rng.bit_generator.state=saved['sampler'];seen=saved['seen']
        history=saved['history'];selected=saved['selected']
        paired=saved.get('paired')
        for arm in ARMS:
            nets[arm].load_state_dict(saved['models'][arm])
            optimizers[arm].load_state_dict(saved['opt'][arm])
    actual=dev.targets.cpu().numpy()
    old_dev=error_summary(dev.old.cpu().numpy()-actual)
    if not history:
        history.append(dict(step=0,presented=0,distinct=0,dev={a:old_dev for a in ('A','B','C')}))
        for arm,net in nets.items():
            path=MODELS/f'n{scale}-{arm}-best.pt'
            save_checkpoint(path,dict(model=net.state_dict(),arm=arm,step=0,signature=signature))
            selected[arm]=dict(step=0,dev=old_dev,weight=bindings(path))
    encoded=time.perf_counter()-started
    total=PLAN[scale]
    for step in range(first+1,total+1):
        xs=rng.integers(0,len(train.targets),size=BATCH)
        seen[xs]=True
        ix=torch.as_tensor(xs,device=device)
        for arm in ARMS:
            net=nets[arm]
            opt=optimizers[arm]
            opt.zero_grad(set_to_none=True)
            delta=net(table,train.indices[ix],groups,*(x[ix] for x in train.contexts[arm]))
            err=delta-(train.targets[ix]-train.old[ix])
            loss=(err/8).square().mean()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),7.)
            opt.step()
            losses[arm].append(loss.detach())
        milestone=step==total or step%256==0 or (scale==4096 and step%128==0)
        if not milestone:continue
        report={k:error_summary(prediction(nets[k],k,dev,table,groups)-actual) for k in ARMS}
        report['A']=old_dev
        sample=dict(step=step,presented=step*BATCH,distinct=int(seen.sum()),seconds=time.perf_counter()-started,
                    train_rmse={k:float(torch.stack(losses[k]).mean().sqrt()*8) for k in ARMS},dev=report)
        history.append(sample)
        for arm in ARMS:
            losses[arm].clear()
            if report[arm]['rmse']<selected[arm]['dev']['rmse']:
                path=MODELS/f'n{scale}-{arm}-best.pt'
                save_checkpoint(path,dict(model=nets[arm].state_dict(),arm=arm,step=step,signature=signature))
                selected[arm]=dict(step=step,dev=report[arm],weight=bindings(path))
        pair_rmse=mean(report[arm]['rmse'] for arm in ARMS)
        if paired is None or pair_rmse<paired['rmse']:
            path=MODELS/f'n{scale}-paired-best.pt'
            save_checkpoint(path,dict(models={k:m.state_dict() for k,m in nets.items()},step=step,signature=signature))
            paired=dict(step=step,rmse=pair_rmse,weight=bindings(path))
        save_checkpoint(latest,dict(signature=signature,step=step,history=history,selected=selected,paired=paired,
                        sampler=rng.bit_generator.state,seen=seen,
                        models={k:m.state_dict() for k,m in nets.items()},opt={k:m.state_dict() for k,m in optimizers.items()}))
        write(OUT/f'train-{scale}.json',dict(scale=scale,session_device=device,parameters_each=parameters,signature=signature,
              train=train.counts,dev=dev.counts,encoding_wall=encoded,actual_steps=step,presentations_per_model=step*BATCH,
              distinct_C=int(seen.sum()),C_seen_fraction=float(seen.mean()),history=history,selected=selected,paired=paired,
              latest=bindings(latest),complete=step==total))
        print(scale,step,{a:round(r['rmse'],5) for a,r in report.items()},round(time.perf_counter()-started,2),flush=True)
        if time.time()>=RESERVE-45:break
