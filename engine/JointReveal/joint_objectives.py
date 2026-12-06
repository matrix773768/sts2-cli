"""Root-normalized objectives in original HP units and a matched sampler."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import accumulate

import numpy as np
import torch

from joint_paths import ROOMS
from joint_rows import padded

TERMS=("C_abs","R_abs","CC","RR","CR")
QUOTAS=(("natural",(4,8,8)),("paired",(9,17,18)),("natural_C",(3,7,6)))


def flatten_natural(rows):
    """Rows from one settled fight keep one source identity in the sampler."""
    result=[]
    for row in rows:
        for name,a in row["c_actions"].items():
            result.append(dict(row,c_actions={name:a},folds={"primary":{name:row["folds"]["primary"][name]}}))
    return result


@dataclass
class Samples:
    indices: torch.Tensor
    valid: torch.Tensor
    start_hp: torch.Tensor
    actual_hp: torch.Tensor

    def subset(self,ix):
        return Samples(self.indices[ix],self.valid[ix],self.start_hp[ix],self.actual_hp[ix])

    def to(self,device):
        return Samples(self.indices.to(device),self.valid.to(device),
                       self.start_hp.to(device),self.actual_hp.to(device))


def prepared(records,path="primary"):
    idx_r,idx_c,hp_r,hp_c,out_r,out_c=[],[],[],[],[],[]
    for r in records:
        q=r["folds"][path]
        names=list(r["actions"])
        cs=r["c_actions"]
        idx_r.append([r["actions"][name] for name in names])
        idx_c.append([z["index"] for z in cs.values()])
        hp_r.append([r["detail"][name]["source_hp"] for name in names])
        hp_c.append([z["hp"] for z in cs.values()])
        out_r.append([np.mean(q[n][0]) for n in names])
        out_c.append([np.mean(q[n][0]) for n in cs])
    def pack(ix,hp,actual):
        row_index=padded(ix,dtype=torch.long,fill=-1)
        seen=torch.arange(row_index.shape[1])[None,:] < torch.tensor(list(map(len,ix)))[:,None]
        return Samples(row_index,seen,padded(hp,torch.float32),padded(actual,torch.float32))
    return pack(idx_c,hp_c,out_c),pack(idx_r,hp_r,out_r)


class Sampler:
    def __init__(self,records):
        self.groups={}
        entries=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
        for i,record in enumerate(records):
            r=record["root"]
            entries[record["kind"],r["room"]][r["seed"]][r["id"]].append(i)
        for key,worlds in entries.items():
            self.groups[key]=tuple(tuple(tuple(ids) for ids in sorted(rows.values(),key=lambda z:z[0]))
                                   for _,rows in sorted(worlds.items()))

    def draw(self,rng):
        ix=[]
        for kind,quotas in QUOTAS:
            for room,quota in zip(ROOMS,quotas,strict=True):
                sources=self.groups[kind,room]
                worlds=rng.integers(len(sources),size=quota)
                fight_roll=rng.random(quota)
                c_roll=rng.random(quota)
                for i,x,y in zip(worlds,fight_roll,c_roll,strict=True):
                    roots=sources[i]
                    sites=roots[int(x*len(roots))]
                    ix.append(sites[int(y*len(sites))])
        return np.asarray(ix,np.int32)


def predictions(model,features,c,r):
    c_pred=c.start_hp-model.c_losses(features,c.indices)
    # A terminal D carries actual HP and never enters the C network.
    if r.valid.any():
        values=model.r_losses(features,r.indices[r.valid])
        r_loss=r.start_hp.new_zeros(r.start_hp.shape).masked_scatter(r.valid,values)
        r_pred=r.start_hp-8*r_loss
    else:
        r_pred=r.start_hp
    return c_pred,r_pred


def normalized(error,mask):
    sizes=mask.flatten(1).sum(1)
    totals=(error.square()*mask).flatten(1).sum(1)
    return (totals/sizes.clamp_min(1)).sum()/(sizes>0).sum().clamp_min(1)


def pair_error(a,b,valid_a,valid_b,within=False):
    mask=valid_a[:,:,None]&valid_b[:,None,:]
    if within:
        mask=mask.triu(1)
    return normalized(a[:,:,None]-b[:,None,:],mask)


def objective(model,features,c,r):
    w_c,w_r=predictions(model,features,c,r)
    a=(w_c-c.actual_hp)/8
    b=(w_r-r.actual_hp)/8
    return (normalized(a,c.valid&(c.indices>=0)),normalized(b,r.valid),
            pair_error(a,a,c.valid,c.valid,True),pair_error(b,b,r.valid,r.valid,True),
            pair_error(a,b,c.valid,r.valid))


def split_optim(model):
    p=model.parameter_groups()
    rates={"shared":.0001,"c":.0001,"r":.0006}
    groups=[dict(params=[x for x in p[name] if x.requires_grad],lr=rates[name],name=name) for name in rates]
    return torch.optim.AdamW([x for x in groups if x["params"]],weight_decay=.01,foreach=False,fused=False)


def gradient_report(model,features,c,r):
    terms=objective(model,features,c,r)
    names=tuple(k.split(".")[0] for k,_ in model.c.named_parameters() if not k.startswith("head."))
    shared=model.parameter_groups()["shared"]
    if not shared[0].requires_grad:
        return dict(frozen=True,norms=None,cosine=None)
    sets={"C":terms[0]+terms[2],"R":terms[1]+terms[3],"CR":terms[4]}
    norms={}
    flat={}
    for key,loss in sets.items():
        gradients=torch.autograd.grad(loss,shared,retain_graph=True,allow_unused=True)
        pieces=[g if g is not None else torch.zeros_like(v) for g,v in zip(gradients,shared,strict=True)]
        vector=torch.cat([v.flatten() for v in pieces])
        flat[key]=vector
        norms[key]=dict(total=float(vector.norm()))
        for name in sorted(set(names)):
            norms[key][name]=float(torch.stack([g.square().sum() for n,g in zip(names,pieces,strict=True) if n==name]).sum().sqrt())
    cos={}
    for a,b in (("C","R"),("C","CR"),("R","CR")):
        vec=flat[a],flat[b]
        cos[a+"/"+b]=float(torch.nn.functional.cosine_similarity(*vec,dim=0))
    return dict(frozen=False,norms=norms,cosine=cos)
