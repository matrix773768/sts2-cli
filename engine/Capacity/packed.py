"""Vectorized frozen sparse adapter. Every array contains observation data only."""
from copy import copy

import numpy as np
import torch

from capacity import cross
from inputs import WIDTH, printed_exhaust_token


def typed(records, forms, enhanced):
    lens = np.concatenate([np.diff(r.ends, prepend=0) for r in records])
    starts = lens.cumsum()-lens
    entities = np.concatenate([np.arange(r.n+r.m)<r.n for r in records])
    owner = np.repeat(np.arange(len(lens)), lens)
    ids = np.concatenate([r.ids for r in records])
    w = np.concatenate([r.weights for r in records])
    row = np.cumsum(entities)-1
    e = row[owner]
    k = (ids[starts]-7000)[owner]
    is_entity = entities[owner]
    identity = ids[starts[entities]+2]
    num = np.zeros((len(identity),24,3),np.float32)
    cards = ids[starts[entities]]==7002
    num[cards,15:18,2]=1
    num[cards,23,2]=1
    if enhanced:
        num[cards,13:15,2]=1
        num[cards,18:23,2]=1
        lookup = np.asarray(forms,dtype=np.float32)
        operands = lookup[np.concatenate([r.static for r in records])[cards]]
        num[cards,18:23,0]=np.nan_to_num(operands)
        num[cards,18:23,1]=~np.isnan(operands)
    keep = ~(is_entity & (np.arange(len(ids))==starts[owner]+2))
    field = (ids-7200)%20
    numeric = is_entity & (ids>=7200) & (ids<7800)
    negative = numeric & (k==2) & np.isin(field,[3,4]) & (w<0)
    def values(mask,j):
        num[e[mask],j,0]=w[mask]
        num[e[mask],j,1:]=1
    normal = numeric & ~negative
    values(normal,field[normal])
    keep[normal]=False
    num[e[negative],field[negative],2]=1
    missing = is_entity & (ids>=9000) & (ids<9600) & (field<13)
    discrete = ((k==2)&(field>=8)&(field<=12) | (k==6)&np.isin(field,[3,4])
                | (k==9)&np.isin(field,[1,2]) | (k==10)&(field==1)
                | np.isin(k,[5,13,14,21,27]) | np.isin(k,[16,17])&(field==0))
    missing &= ~discrete
    num[e[missing],field[missing],2]=1
    keep[missing]=False
    printed = is_entity & (ids>=8100)&(ids<=8102)
    values(printed,ids[printed]-8100+15)
    cost = np.flatnonzero(printed & (ids==8100))
    num[e[cost],23,0]=ids[cost+11]==printed_exhaust_token()
    num[e[cost],23,1:]=1
    unknown = printed & (ids==8100)&(w<0)
    num[e[unknown],15]=[0,0,1]
    keep[printed & ~unknown]=False
    preview = is_entity & (ids>=13990)
    if enhanced:
        preview &= ids<=13993
        present = preview & ((ids%2)==1)
        values(present,13+(ids[present]-13990)//2)
    keep[preview]=False
    ids[negative]=6800+(field[negative]-3)*8+np.minimum(7,(-8*w[negative]).astype(int))
    ids[unknown]=6816+np.minimum(7,(-8*w[unknown]).astype(int))
    w[negative|unknown]=1
    lengths = np.add.reduceat(keep.astype(np.int64),starts) if np.all(lens) else np.bincount(owner[keep],minlength=len(lens))
    ids,w=ids[keep],w[keep]
    out=[]
    i=j=h=0
    for r in records:
        v=copy(r)
        v.ends=lengths[i:i+r.n+r.m].cumsum()
        count=v.ends[-1]
        v.ids,v.weights=ids[j:j+count],w[j:j+count]
        v.numeric=num[h:h+r.n].reshape(r.n,WIDTH)
        v.identity=identity[h:h+r.n]
        i+=r.n+r.m
        j+=count
        h+=r.n
        out.append(v)
    return out


def collate(views,mode):
    d=cross.collate(views,"plus" if mode=="C+2" else "B")
    for key,attribute in (("identity","identity"),("num","numeric")):
        d[key]=torch.from_numpy(np.concatenate([getattr(v,attribute) for v in views]))
    return d

class Corpus:
    """Pack in observation order once, gather contiguous segments in permutation order."""
    def __init__(self, views, mode, unique_bags=False):
        self.data = collate(views,mode)
        self.bags=None
        if unique_bags:
            d=self.data
            # Compare exact token and float bit patterns, including their order.
            pair=np.empty((len(d["ids"]),2),np.int32)
            pair[:,0]=d["ids"].numpy()
            pair[:,1]=d["weights"].numpy().view(np.int32)
            ends=d["offsets"].numpy()
            lookup={}
            index=np.empty(len(ends)-1,dtype=np.int64)
            for i,(start,end) in enumerate(zip(ends,ends[1:])):
                key=pair[start:end].tobytes()
                index[i]=lookup.setdefault(key,i)
            self.bags=index
        self.spans = {}
        sizes = dict(entity=[v.n for v in views], action=[v.m for v in views],
                     link=[len(v.links) for v in views])
        if mode=="C+2":
            sizes.update(gs=[len(v.graph[0]) for v in views], gr=[len(v.graph[1]) for v in views],
                         gk=[len(v.graph[2]) for v in views], free=[len(v.focus)**2 for v in views])
        sizes["etok"]=[v.ends[v.n-1] for v in views]
        sizes["atok"]=[v.ends[-1]-v.ends[v.n-1] for v in views]
        self.entity_total=sum(sizes["entity"])
        self.etok_total=sum(sizes["etok"])
        for key,length in sizes.items():
            self.spans[key]=np.r_[0,np.cumsum(length,dtype=np.int64)]

    def select(self,ids):
        subset=ids.numpy()
        index,delta,lengths={},{},{}
        for key,ends in self.spans.items():
            starts=ends[subset]
            lens=ends[subset+1]-starts
            offset=lens.cumsum()-lens-starts
            index[key]=torch.from_numpy(np.arange(lens.sum())-np.repeat(offset,lens))
            delta[key]=torch.from_numpy(offset)
            lengths[key]=torch.from_numpy(lens)
        d=self.data
        e,a=index["entity"],index["action"]
        out=dict(size=len(ids))
        for k in ("identity","num","static","degree"):
            out[k]=d[k][e]
        local=torch.arange(len(ids))
        owner=local.repeat_interleave(lengths["entity"])
        ao=local.repeat_interleave(lengths["action"])
        out.update(owner=owner,action_owner=ao,groups=d["groups"][e]+7*(local-ids)[owner],
                   group_norm=d["group_norm"].view(-1,7,1)[ids].reshape(-1,1),menu_norm=d["menu_norm"][ids])
        for k in ("src","tgt"):
            src=d[k][a]
            out[k]=torch.where(src>=0,src+delta["entity"][ao],-1)
        out["link"]=d["link"][index["link"]]+delta["entity"].repeat_interleave(lengths["link"])[:,None]
        bags=torch.cat((e,a+self.entity_total))
        if self.bags is None:
            tokens=torch.cat((index["etok"],index["atok"]+self.etok_total))
        else:
            unique,inverse=np.unique(self.bags[bags.numpy()],return_inverse=True)
            out["bag_inverse"]=torch.from_numpy(inverse)
            bags=torch.from_numpy(unique)
            starts=d["offsets"][bags]
            lens=d["offsets"][bags+1]-starts
            tokens=torch.arange(lens.sum())+(starts-lens.cumsum(0)+lens).repeat_interleave(lens)
        out["ids"]=d["ids"][tokens]
        out["weights"]=d["weights"][tokens]
        out["offsets"]=torch.nn.functional.pad((d["offsets"][bags+1]-d["offsets"][bags]).cumsum(0),(1,0))
        if "gs" in index:
            for k in ("gs","gr"):
                edges=d[k][index[k]]
                for col,space in enumerate(("entity","gk")):
                    edges[:,col]+=delta[space].repeat_interleave(lengths[k])
                out[k]=edges
            out["gk"]=d["gk"][index["gk"]]
            out["sender_mass"]=d["sender_mass"][index["gk"]]
            out["receiver_norm"]=d["receiver_norm"][e]
            for k in ("free_s","free_r"):
                out[k]=d[k][index["free"]]+delta["entity"].repeat_interleave(lengths["free"])
        return out
