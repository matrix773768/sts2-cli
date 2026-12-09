"""Matched long-term OV64 objective, with Boss growth only on legal paired Queries."""
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from op_paths import OUT, open_pin, read
from ov_features import query_lock
from ov_model import D, INPUT_KEYS, OFFSET, OV64, Panel as OldPanel

TASKS=("survival","resources","delta_p","delta_W","delta_z","floors","boss_progress","real_win")


class OVProgress(OV64):
    def __init__(self,build_dim):
        super().__init__(build_dim)
        self.summary[0]=nn.Linear(self.summary[0].in_features+2*5*2,96)
        self.growth=nn.Sequential(nn.Linear(D+16+8+4,D),nn.SiLU(),nn.Linear(D,3))

    def forward(self,pre,post,graph,kind,action,phase,boss,scalars,bv0,bv1,query,main_only=False):
        n=len(pre)
        topology=self.map(self.node(graph).flatten(1))
        tokens=self.tokens(torch.stack((action,phase,boss),-1)).flatten(1)
        encounter=self.bv_query(query)
        scale=bv0.new_tensor((1.,20.,100.,1.))
        bv0,bv1=bv0/scale,bv1/scale
        x=self.summary(torch.cat((self.build(pre),self.build(post),topology,tokens,self.kinds(kind),
                                  scalars,bv0.flatten(1),bv1.flatten(1),encounter.flatten(1)),-1))
        raw=self.outcomes(x)
        output=torch.cat((raw[:,:6],raw[:,6:]+scalars[:,-4:].repeat(1,3)),-1)
        if main_only:
            return output,None
        horizons=self.time.weight[None,:,None].expand(n,-1,5,-1)
        keys=encounter[:,None].expand(-1,3,-1,-1)
        previous=bv0[:,None,:,0,:].expand(-1,3,-1,-1)
        grow=self.growth(torch.cat((x[:,None,None].expand(-1,3,5,-1),keys,horizons,previous),-1))
        return output,grow


class Panel(OldPanel):
    def __init__(self,role,device,metadata=False,*,manifest_path=None):
        self.manifest=read(OUT/f"labels-{role}.json" if manifest_path is None else manifest_path)
        assert tuple(map(tuple,self.manifest["query_panel"]))==query_lock()
        self.metadata=[]
        blocks={}
        sizes={"state":0,"graphs":0}
        for shard in self.manifest["index"]:
            with np.load(open_pin(shard["tensors"]),allow_pickle=False) as a:
                for name in a.files:
                    arr=a[name]
                    if name in OFFSET:
                        arr=np.where(arr<0,arr,arr+sizes[OFFSET[name]])
                    blocks.setdefault(name,[]).append(arr)
                sizes["state"]+=len(a["state"])
                sizes["graphs"]+=len(a["graphs"])
            if metadata:
                self.metadata.extend(read(open_pin(shard["records"])))
        self.data={}
        for name in list(blocks):
            self.data[name]=torch.from_numpy(np.concatenate(blocks.pop(name))).to(device)
        self.device=device
        self.rows=len(self.data["y"])
        self.build_dim=self.data["state"].shape[-1]
        self.boss=torch.tensor([k[2]=="Boss" for k in query_lock()],device=device)
        assert not metadata or len(self.metadata)==self.rows

    def targets(self,ix):
        d=self.data
        old=d["original"][ix]
        new=d["future"][ix]
        future=new.clamp_min(0)
        q=d["query"][old]
        equal=q[:,None,:,None]==d["query"][future][:,:,None,:]
        eligible=equal.any(-1)&(new>=0).unsqueeze(-1)
        which=equal.long().argmax(-1)
        full=d["bv"][future][...,0,:].gather(2,which[...,None].expand(-1,-1,-1,4))
        ref=d["bv"][old][:,None,:,0,:]
        growth=(full-ref)[...,[0,2,3]]/full.new_tensor((1,20,1))
        mask=torch.stack((eligible,eligible,eligible&self.boss[q.long()][:,None,:]),-1)
        return d["y"][ix],d["mask"][ix],torch.where(mask,growth,0.),mask


def totals(output,expected):
    raw,grow=output
    y,mask,delta,eligible=expected
    prob=F.binary_cross_entropy_with_logits(raw[:,:6],y[:,:6],reduction="none")
    reg=(torch.cat((raw[:,:6].sigmoid(),raw[:,6:]),-1)-y).square()
    loss=torch.cat((prob[:,:3],reg[:,3:5],prob[:,5:6],reg[:,6:]),-1)
    groups=(slice(0,3),slice(6,18),slice(3,4),slice(4,5),slice(5,6))
    summed=[(loss[:,ids]*mask[:,ids]).sum() for ids in groups]
    counts=[mask[:,ids].sum() for ids in groups]
    diff=((grow-delta).square()*eligible).sum(dim=(0,1,2)) if grow is not None else raw.new_zeros(3)
    return torch.stack((*summed[:2],*diff,*summed[2:])),torch.stack((*counts[:2],*eligible.sum(dim=(0,1,2)),*counts[2:]))


def losses(sums,counts):
    terms=sums/counts.clamp_min(1)
    main=terms[5:].mean()
    aux=(terms[0]+terms[1]+terms[2:5].mean())/3
    return main,aux,terms
