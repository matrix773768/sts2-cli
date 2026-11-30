"""Ragged PyTorch counterpart of model.rs. Static input coefficients never contain weights."""
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

H=32
GROUPS=7
TOKENS=14512
PREVIEW=13990

def array(x,dtype="int64"):
    return np.asarray(x,dtype=dtype)

class Record:
    def __init__(self,raw,static):
        p=raw["p"]
        self.name=raw["name"]
        self.group=raw["group"]
        self.held=raw["eval"]
        self.labels=array(raw["labels"],"float32").reshape(-1,2)
        self.groups=array(p["groups"])
        self.static=array(p["static_rows"])
        self.n=len(self.groups)
        self.act=array(p["actions"]).reshape(-1,3)
        self.m=len(self.act)
        self.ends=array(p["ends"])
        self.ids=array(p["ids"])
        self.weights=array(p["weights"],"float32")
        self.links=array(p["links"]).reshape(-1,2)
        self.focus=array(p["focus"])
        # Local pairs only. The map, complete deck and unknown draw multiset never enter this matrix.
        self.focus_masks=static[self.static[self.focus]]

    def attention_pairs(self):
        x=self.focus_masks
        rd,wr,listen,emit,modify=(x[:,i] for i in range(5))
        resource=((rd[:,None]&wr)!=0)|((wr[:,None]&rd)!=0)
        event=((listen[:,None]&emit)!=0)|((emit[:,None]&listen)!=0)
        modifier=((modify[:,None]|modify)!=0)&((wr[:,None]&wr)!=0)
        bias=np.stack((resource,event,modifier),axis=-1).astype("float32").reshape(-1,3)
        return np.repeat(self.focus,len(self.focus)),np.tile(self.focus,len(self.focus)),bias

def collate(records,interaction=True):
    cols={k:[] for k in ("eid","ew","elen","aid","aw","alen","groups","static","src","tgt","owner","action_owner","link","recv","send","bias")}
    n=0
    for b,r in enumerate(records):
        cut=r.ends[r.n-1]
        lens=np.diff(r.ends,prepend=0)
        for key,value in (("eid",r.ids[:cut]),("ew",r.weights[:cut]),("elen",lens[:r.n]),
                          ("aid",r.ids[cut:]),("aw",r.weights[cut:]),("alen",lens[r.n:]),
                          ("groups",r.groups+b*GROUPS),("static",r.static),("owner",np.full(r.n,b,dtype="int64")),
                          ("action_owner",np.full(r.m,b,dtype="int64")),("link",r.links+n)):
            cols[key].append(value)
        for k,local in (("src",r.act[:,0]),("tgt",r.act[:,1])):
            cols[k].append(np.where(local>=0,local+n,-1))
        if interaction:
            recv,send,bias=r.attention_pairs()
            cols["recv"].append(recv+n);cols["send"].append(send+n);cols["bias"].append(bias)
        n+=r.n
    d={k:torch.from_numpy(np.concatenate(v)) for k,v in cols.items() if v}
    d["ids"]=torch.cat((d.pop("eid"),d.pop("aid")))
    d["weights"]=torch.cat((d.pop("ew"),d.pop("aw")))
    lens=torch.cat((d.pop("elen"),d.pop("alen")))
    d["offsets"]=torch.cat((torch.zeros(1,dtype=torch.long),lens.cumsum(0)))
    d["size"]=len(records)
    d["degree"]=torch.bincount(d["link"][:,1],minlength=n).clamp_min(1).float()[:,None]
    d["group_norm"]=torch.bincount(d["groups"],minlength=GROUPS*len(records)).clamp_min(1).float().sqrt()[:,None]
    d["menu_norm"]=torch.bincount(d["action_owner"],minlength=len(records)).clamp_min(1).float()[:,None]
    return d

def aggregate(x,index,count):
    return x.new_zeros((count,x.shape[1])).index_add(0,index,x)

def normalized(logits,index,count):
    maximum=logits.new_full((count,),float("-inf")).scatter_reduce_(0,index,logits.detach(),reduce="amax")
    shift=logits-maximum[index]
    denom=logits.new_zeros(count).index_add(0,index,shift.exp())
    return shift-denom[index].log()

class Network(nn.Module):
    def __init__(self,mode,rows):
        super().__init__()
        self.mode=mode
        def param(*shape,scale=0.1,center=0.):
            return nn.Parameter(torch.randn(shape)*scale+center)
        self.emb=param(TOKENS,H,scale=.12)
        self.enc=param(H,H,scale=.16);self.eb=param(H,scale=.01);self.parent=param(H,center=.6)
        self.group_weight=param(GROUPS,H,scale=.12)
        self.actor=param(H,H,scale=.16);self.ab=param(H,scale=.01)
        self.src=param(H,center=.8);self.tgt=param(H,center=.8);self.ctx=param(H,center=.8);self.menu=param(H,center=.8)
        self.heads=param(5,H);self.out=param(5,scale=.01)
        self.att=nn.Parameter(torch.tensor([1.,1.,.8,1.2,.6]))
        self.rows=rows
        tokens=[t for feats,_ in rows for t in feats]
        self.register_buffer("sid",torch.tensor([int(t) for t,_ in tokens]))
        self.register_buffer("sw",torch.tensor([v for _,v in tokens],dtype=torch.float32))
        self.register_buffer("soff",torch.tensor(np.cumsum([0]+[len(r[0]) for r in rows])))
        self._cache=None
    def static_vectors(self):
        if torch.is_grad_enabled() or self.training:
            return F.embedding_bag(self.sid,self.emb,self.soff,mode="sum",per_sample_weights=self.sw,include_last_offset=True)
        key=(self.emb.data_ptr(),self.emb._version,self.emb.device)
        if self._cache is None or self._cache[0]!=key:
            self._cache=(key,F.embedding_bag(self.sid,self.emb,self.soff,mode="sum",per_sample_weights=self.sw,include_last_offset=True))
        return self._cache[1]

    def lookup_static(self, indices):
        if not self.training and not torch.is_grad_enabled():
            return self.static_vectors()[indices]
        # Only used forms need a gradient on this batch. Empty bags share row zero.
        unique, inverse=torch.unique(indices,return_inverse=True)
        starts=self.soff[unique]
        lengths=self.soff[unique+1]-starts
        ends=lengths.cumsum(0)
        offsets=F.pad(ends,(1,0))
        index=(starts-offsets[:-1]).repeat_interleave(lengths)+torch.arange(ends[-1],device=indices.device)
        vec=F.embedding_bag(self.sid[index],self.emb,offsets,mode="sum",per_sample_weights=self.sw[index],include_last_offset=True)
        return vec[inverse]
    def interact(self,x,d):
        return x
    def forward(self,d):
        ids=d["ids"]
        w=d["weights"] if self.mode!="A" else d["weights"]*(ids<PREVIEW)
        raw=F.embedding_bag(ids,self.emb,d["offsets"],mode="sum",per_sample_weights=w,include_last_offset=True)
        n=d["groups"].numel();n_batch=d["size"]
        x=raw[:n]
        if self.mode!="A":
            x=x+self.lookup_static(d["static"])
        links=d["link"]
        msg=aggregate(x[links[:,0]],links[:,1],n)/d["degree"]
        x=((x+msg*self.parent)@self.enc+self.eb).tanh()
        if self.mode=="C" and len(d["recv"]):
            r,s=d["recv"],d["send"]
            q=x[r].reshape(-1,2,16);k=x[s].reshape(-1,2,16)
            scores=(q*k).sum(-1)*(.25*self.att[:2])
            guide=d["bias"]@self.att[2:]
            scores=scores+torch.stack((torch.zeros_like(guide),guide),dim=1)
            w=torch.stack([normalized(scores[:,j],r,n).exp() for j in (0,1)],dim=1)
            x=x+0.5*aggregate((w[:,:,None]*k).reshape(-1,H),r,n)
        x=self.interact(x,d)
        pool=aggregate(x,d["groups"],n_batch*GROUPS)/d["group_norm"]
        ctx=(pool.reshape(n_batch,GROUPS,H)*self.group_weight).sum(1).tanh()
        def gather(idx):return x[idx.clamp_min(0)]*(idx>=0)[:,None]
        ah=(raw[n:]+self.src*gather(d["src"])+self.tgt*gather(d["tgt"])+self.ctx*ctx[d["action_owner"]])
        ah=(ah@self.actor+self.ab).tanh()
        logits=ah@self.heads[0]+self.out[0]
        logp=normalized(logits,d["action_owner"],n_batch)
        vc=(ctx+self.menu*aggregate(ah,d["action_owner"],n_batch)/d["menu_norm"]).tanh()
        return logits,logp,vc@self.heads[1:3].T+self.out[1:3],ah@self.heads[3:].T+self.out[3:]
    def export(self,key):
        names=("emb","enc","eb","parent","group_weight","actor","ab","src","tgt","ctx","menu","heads","out","att")
        return b"REP3A001"+bytes(["ABC".index(self.mode)])+key.encode("ascii")+b"".join(getattr(self,k).detach().cpu().numpy().astype("<f4").tobytes() for k in names)
