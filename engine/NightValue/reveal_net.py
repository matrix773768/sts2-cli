"""Small entity readout for an immediate reveal versus an actual deterministic plan."""

import time

import numpy as np
import torch
from torch import nn

from h_runtime import p
from fv_model import Inventory, residual_state_rows, scale, token
from fv_learning import pad_lists


def public_action(board,alt,ref,value):
    i=alt['card']
    c=board['hand'][i] if i is not None else {}
    e=alt['target']
    enemy=board['enemies'][e] if e is not None and e<len(board['enemies']) else {}
    link=e+1 if enemy else 0
    partial=alt.get('partial')
    ds=partial['player'] if partial else (0,0,0)
    es=partial['enemy'] if partial else []
    d=es[e] if enemy and e<len(es) else (0,0)
    hp=board['hp']
    end=ref['end']
    facts=[
        token(c.get('kind') or alt['kind']),token(alt['event']),token(alt['binding'].split(' {',1)[0]),
        scale(i+1 if i is not None else 0,8),float(i is not None),
        scale(c.get('level',0),2),scale(c.get('cost',0),4),scale(c.get('damage',0),20),scale(c.get('block',0),20),
        scale(len(c.get('variables',[])),4),scale(len(c.get('cost_modifiers',[])),4),
        scale(board['energy'],4),scale(len(board['hand']),8),scale(sum(n for _,n in board['bag']),16),
        scale(len(board['top']),6),scale(len(board['bottom']),6),scale(len(board['discard']),16),
        scale(hp,80),scale(value-hp,24),scale(end['hp']-hp,24),float(end.get('terminal') or False),
        scale(len(ref['actions']),12),scale(enemy.get('hp',0),40),scale(enemy.get('block',0),20),
        float(partial is not None),scale(ds[0],20),scale(ds[1],20),scale(ds[2],4),scale(d[0],20),scale(d[1],20),
        scale(board['round'],8),float(c.get('card_type')=='Skill'),float(c.get('card_type')=='Attack'),
    ]
    return facts,link


def encode(roots):
    inv=Inventory()
    here=[];ends=[];actions=[];targets=[];routes=[];labels=[];root_groups=[]
    terminal={'terminal':True,'hp':0}
    for i,r in enumerate(roots):
        board=r['root']
        reference=r['reference']
        b=reference['end']
        own=residual_state_rows(board,r['deck'],inv)
        future=[0] if b.get('terminal') else residual_state_rows(b,r['deck'],inv)
        route=[1+min(n,63) for n in reference['actions'][:32]]
        route+= [0]*(32-len(route))
        for a in r['chosen']:
            meta,slot=public_action(board,a,reference,r['reference_value'])
            here.append(own);ends.append(future);actions.append(meta)
            targets.append(slot);routes.append(route);root_groups.append(i)
            labels.append(r.get('targets',{}).get(str(a['action']),0.))
    table=torch.as_tensor(np.asarray(inv.table,np.float32))
    shape=max(2,1+int(table[:,0].max().item()))
    bundle=(torch.from_numpy(pad_lists(here)),torch.from_numpy(pad_lists(ends)),torch.tensor(actions,dtype=torch.float32),
            torch.tensor(targets,dtype=torch.long),torch.tensor(routes,dtype=torch.long))
    return table,shape,bundle,torch.tensor(labels,dtype=torch.float32),np.array(root_groups)


def mlp(n,w):
    return nn.Sequential(nn.Linear(n,w),nn.SiLU(),nn.Linear(w,w),nn.SiLU())


class RevealNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.ids=nn.Embedding(8192,12,padding_idx=0)
        self.row=mlp(48,40)
        self.player=mlp(80,40)
        self.enemy=mlp(80,40)
        self.path=nn.Embedding(64+1,12,padding_idx=0)
        self.position=nn.Embedding(32,12)
        self.path_read=mlp(24,24)
        self.action=mlp(36+30,40)
        self.out=nn.Sequential(nn.Linear(40*6+24,64),nn.LayerNorm(64),nn.SiLU(),nn.Linear(64,1))
        nn.init.zeros_(self.out[-1].weight)
        nn.init.zeros_(self.out[-1].bias)

    def state(self,table,i,groups):
        rows=table[i.long()]
        encoded=self.row(torch.cat((self.ids(rows[...,1:4].long()).flatten(-2),rows[...,4:]),dim=-1))
        index=rows[...,0].long()
        links=index.unsqueeze(-1).expand_as(encoded)
        mask=i!=0
        count=encoded.new_zeros((len(i),groups)).scatter_add_(1,index,mask.to(encoded.dtype))
        agg=encoded.new_zeros((len(i),groups,encoded.size(-1))).scatter_add_(1,links,encoded*mask.unsqueeze(-1))
        means=agg/count.unsqueeze(-1).clamp_min(1)
        features=torch.cat((means,agg/8),-1)
        player=self.player(features[:,0])*(count[:,0:1]>0)
        each=self.enemy(features[:,1:])*(count[:,1:]>0).unsqueeze(-1)
        foes=each.sum(1)/(count[:,1:]>0).sum(1,keepdim=True).clamp_min(1)
        return player,foes,each

    def forward(self,table,groups,current,reference_meta,action,target,route):
        p,e,each=self.state(table,current,groups)
        q,f,_=self.state(table,reference_meta,groups)
        where=each[(torch.arange(len(each)),(target-1).clamp_min(0))]*(target>0).unsqueeze(-1)
        acts=self.action(torch.cat((self.ids(action[:,:3].long()).flatten(-2),action[:,3:]),-1))
        r=self.path_read(torch.cat((self.path(route),self.position(torch.arange(32))[None].expand(len(route),-1,-1)),-1))
        keep=(route!=0).unsqueeze(-1)
        path=(r*keep).sum(1)/keep.sum(1).clamp_min(1)
        return self.out(torch.cat((p,e,q,f,where,acts,path),-1)).flatten()*8


class Predictor:
    def __init__(self,model):
        self.model=model.eval()

    @torch.inference_mode()
    def __call__(self,rpc,index,score):
        started=time.perf_counter_ns()
        state=dict(root=rpc['root'],deck=rpc['deck'],reference=rpc['c_menu'][index],
                   reference_value=score,chosen=rpc['random'])
        table,groups,data,_,_=encode([state])
        encoded=time.perf_counter_ns()
        forward=self.model(table,groups,*data).tolist()
        return forward,encoded-started,time.perf_counter_ns()-encoded
