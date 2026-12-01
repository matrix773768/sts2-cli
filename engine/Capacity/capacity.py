"""REP-3C policy/value network. All per-batch deduplication retains autograd."""
import hashlib
import json
import sys
import zlib
from copy import copy
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from inputs import WIDTH, MECH, INPUT_KEY, prepare
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"CrossZone"))
import cross
base=cross.base
H=64
ROLE=H+WIDTH+MECH
CONTEXT=7*(H+1)

class OrderedLinear(torch.autograd.Function):
    """Rust Linear::run starts with bias, then adds individually rounded products."""
    @staticmethod
    def forward(ctx,x,weight,bias):
        ctx.save_for_backward(x,weight)
        parts=[]
        # Bound temporary storage independently of the PPO microbatch.
        for rows in x.split(128):
            terms=rows[:,:,None]*weight.T
            terms=torch.cat((bias.expand(len(rows),1,-1),terms),dim=1)
            lengths=torch.full((len(rows),1),terms.shape[1],device=x.device,dtype=torch.long)
            parts.append(torch.segment_reduce(terms,"sum",axis=1,lengths=lengths,unsafe=True)[:,0])
        return torch.cat(parts)

    @staticmethod
    def backward(ctx,grad):
        x,weight=ctx.saved_tensors
        return grad @ weight, grad.T @ x, grad.sum(0)

def batch(records, mode, forms):
    """Bind fresh local offsets once. Cached observation views contain no model weights."""
    enhanced = mode != "A2"
    views = []
    for record in records:
        if not hasattr(record, "capacity") or record.capacity[0] is not forms:
            record.capacity = (forms, {})
        cache = record.capacity[1]
        if enhanced not in cache:
            view = copy(record)
            del view.capacity
            view.ids, view.weights, lengths, view.identity, view.numeric = prepare(record, forms, enhanced)
            view.ends = lengths.cumsum()
            cache[enhanced] = view
        views.append(cache[enhanced])
    tensors = cross.collate(views, "plus" if mode == "C+2" else "B")
    tensors["identity"] = torch.from_numpy(np.concatenate([v.identity for v in views]))
    tensors["num"] = torch.from_numpy(np.concatenate([v.numeric for v in views]))
    return tensors

class Policy(nn.Module):
    def __init__(self,mode,rows,kinds,rounds=2):
        super().__init__()
        if mode not in ("A2","B2","C+2") or rounds not in (1,2):
            raise ValueError((mode,rounds))
        self.mode=mode;self.rounds=rounds
        self.emb=nn.Embedding(13995,32)
        nn.init.normal_(self.emb.weight,std=.12)
        self.ident=nn.Linear(32,H);self.cat=nn.Linear(32,H,bias=False)
        self.numerical=nn.Linear(WIDTH,H,bias=False);self.mechanism=nn.Linear(MECH,H,bias=False)
        self.residual=nn.Linear(H,H);self.parent=nn.Parameter(torch.full((H,),.65))
        self.actor_ctx=nn.Sequential(nn.Linear(CONTEXT,96),nn.Tanh(),nn.Linear(96,H),nn.Tanh())
        self.value_ctx=nn.Sequential(nn.Linear(CONTEXT,96),nn.Tanh(),nn.Linear(96,H),nn.Tanh())
        self.action=nn.Linear(32,96);self.source=nn.Linear(ROLE,96,bias=False)
        self.target=nn.Linear(ROLE,96,bias=False);self.global_action=nn.Linear(H,96,bias=False)
        self.actor=nn.Linear(96,H);self.logit=nn.Linear(H,1)
        self.critic=nn.Linear(2*H+WIDTH+MECH,H);self.value=nn.Linear(H,2)
        if mode!="A2":
            self.memb=nn.Embedding(512,MECH)
            nn.init.normal_(self.memb.weight,std=.12)
            self.register_buffer("mid",torch.tensor([int(t)-14000 for feats,_ in rows for t,w in feats]))
            self.register_buffer("mw",torch.tensor([w for feats,_ in rows for t,w in feats]))
            self.register_buffer("moff",torch.tensor(np.cumsum([0]+[len(f) for f,_ in rows])))
        if mode=="C+2":
            self.gain=nn.Parameter(.65+.1*torch.randn(kinds,H));self.offset=nn.Parameter(.05*torch.randn(kinds,H))
            self.free_scale=nn.Parameter(torch.ones(1));self.port=nn.Linear(WIDTH+MECH,H,bias=False)
        self._cached=None

    def table(self,ids):
        starts=self.moff[ids];lens=self.moff[ids+1]-starts;offsets=F.pad(lens.cumsum(0),(1,0))
        ix=(starts-offsets[:-1]).repeat_interleave(lens)+torch.arange(offsets[-1],device=ids.device)
        return F.embedding_bag(self.mid[ix],self.memb.weight,offsets,mode="sum",
                               per_sample_weights=self.mw[ix],include_last_offset=True)

    def static(self,ids,forms):
        if self.training or torch.is_grad_enabled():
            unique,idx=torch.unique(ids,return_inverse=True)
            ident=self.ident(self.emb(unique)).tanh()[idx]
            if self.mode=="A2":return ident,ident.new_zeros((len(ids),MECH))
            u,idx=torch.unique(forms,return_inverse=True)
            return ident,self.table(u)[idx]
        params=[self.emb.weight,self.ident.weight,self.ident.bias]
        if self.mode!="A2":params.extend((self.memb.weight,self.mid,self.mw,self.moff))
        key=tuple((p.data_ptr(),p._version,p.device,p.dtype) for p in params)
        if self._cached is None or self._cached[0]!=key:
            stable=self.ident(self.emb.weight[:6657]).tanh()
            mech=None if self.mode=="A2" else self.table(torch.arange(len(self.moff)-1,device=ids.device))
            self._cached=(key,stable,mech)
        _,i,m=self._cached
        return i[ids],m[forms] if m is not None else i.new_zeros((len(ids),MECH))

    def interact(self,x,d,raw):
        if self.mode!="C+2":return x
        r,s=d["free_r"],d["free_s"];n=len(x)
        if len(r):
            score=(x[r,:16]*x[s,:16]).sum(1)*self.free_scale*.25
            w=base.normalized(score,r,n).exp()
            x=x+.5*F.pad(base.aggregate(w[:,None]*x[s,:16],r,n),(0,H-16))
        src,hub,count=d["gs"].T;recv,k=d["gr"].T;kind=d["gk"]
        if len(kind):
            direct=self.port(raw)
            for _ in range(self.rounds):
                z=base.aggregate((x[src]+direct[src])*count[:,None],hub,len(kind))/d["sender_mass"]
                msg=(z*self.gain[kind]+self.offset[kind]).tanh()
                x=x+.5*base.aggregate(msg[k],recv,n)/d["receiver_norm"]
        return x

    def forward(self,d,direct_actor=False,ordered_pool=False):
        n=len(d["identity"]);b=d["size"];num=d["num"]
        sparse=F.embedding_bag(d["ids"],self.emb.weight,d["offsets"],per_sample_weights=d["weights"],mode="sum",include_last_offset=True)
        if "bag_inverse" in d:
            sparse=sparse[d["bag_inverse"]]
        ident,mech=self.static(d["identity"],d["static"])
        raw=torch.cat((num,mech),1)
        independent=(ident+self.cat(sparse[:n])+self.numerical(num)+self.mechanism(mech)).tanh()
        s,t=d["link"].T
        msg=base.aggregate(independent[s],t,n)/d["degree"]
        x=independent+.5*self.residual(independent+self.parent*msg).tanh()
        x=self.interact(x,d,raw)
        gi=d["groups"]
        counts=torch.bincount(gi,minlength=b*7)
        if ordered_pool:
            # Match Rust's entity traversal within each of the seven public groups.
            order=gi.argsort(stable=True)
            pooled=torch.segment_reduce(x[order],"sum",lengths=counts,unsafe=True)
        else:
            pooled=base.aggregate(x,gi,b*7)
        pool=pooled/d["group_norm"]
        count=counts.float().log1p()[:,None]
        context=torch.cat((pool,count),1).reshape(b,CONTEXT)
        if ordered_pool:
            first=self.actor_ctx[0]
            z=OrderedLinear.apply(context,first.weight,first.bias)
            context_a=self.actor_ctx[2](z.tanh()).tanh()
        else:
            context_a=self.actor_ctx(context)
        context_v=self.value_ctx(context)
        role=F.pad(torch.cat((x,raw),1),(0,0,1,0))
        si=(d["src"]+1).clamp_min(0);ti=(d["tgt"]+1).clamp_min(0);owner=d["action_owner"]
        if direct_actor:
            joined=torch.cat((sparse[n:],role[si],role[ti],context_a[owner]),1)
            weight=torch.cat((self.action.weight,self.source.weight,self.target.weight,self.global_action.weight),1)
            mix=F.linear(joined,weight,self.action.bias)
        else:
            def project(index,layer):
                unique,inverse=torch.unique(index,return_inverse=True)
                return layer(role[unique])[inverse]
            mix=self.action(sparse[n:])+project(si,self.source)+project(ti,self.target)+self.global_action(context_a)[owner]
        ah=self.actor(mix.tanh()).tanh()
        logits=self.logit(ah)[:,0];lp=base.normalized(logits,owner,b)
        public=base.aggregate(raw,d["owner"],b)/torch.bincount(d["owner"],minlength=b).float().clamp_min(1)[:,None]
        menu=base.aggregate(ah,owner,b)/d["menu_norm"]
        value=self.value(self.critic(torch.cat((context_v,menu,public),1)).tanh())
        return logits,lp,value,x

    def export(self,directory,db):
        directory.mkdir(exist_ok=True,parents=True)
        tensors={};data=bytearray()
        for name,p in self.named_parameters():
            x=p.detach().cpu().numpy()
            if x.ndim==2 and name.endswith(".weight") and name not in ("emb.weight","memb.weight"):x=x.T
            x=np.ascontiguousarray(x,dtype="<f4")
            tensors[name]=[len(data)//4,*x.shape];data.extend(x.tobytes())
        (directory/"capacity.bin").write_bytes(data)
        (directory/"capacity.json").write_text(json.dumps(dict(version="rep/capacity-1",mode=self.mode,rounds=self.rounds,
            base=db["key"],graph=db["graph_key"],input=INPUT_KEY,sha256=hashlib.sha256(data).hexdigest(),crc32=zlib.crc32(data),tensors=tensors)),encoding="utf8")
