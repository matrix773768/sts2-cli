"""Same-capacity H/M networks, signed HP. Only whole-hand slots reach the query keys."""
import torch
import torch.nn as nn
import torch.nn.functional as F
from features13 import NW
def mlp(a,b,c):return nn.Sequential(nn.Linear(a,b),nn.SiLU(),nn.Linear(b,c))
def lookup(table,x):return table(x.long()).flatten(-2)
class Hand(nn.Module):
    def __init__(self):
        super().__init__()
        self.merge=mlp(24+48,64,128)
    def forward(self,s,g):
        h=torch.cat((s,g[:,None].expand(-1,s.size(1),-1)),-1)
        return self.merge(h).view(len(s),s.size(1),4,32)
class Reader(nn.Module):
    def __init__(self):
        super().__init__()
        self.kv=nn.Linear(32,24)
    def forward(self,q,z):
        # q has no branch or card axis. K/V are wholly within one hand.
        assert z.ndim==4 and tuple(z.shape[2:])==(4,32)
        n,k=z.shape[:2]
        key,value=self.kv(z).chunk(2,-1)
        query,gate,mask=q
        weights=(torch.bmm(key.flatten(1,2),query.transpose(1,2))*.288675135)
        weights=weights.view(n,k,4,-1).softmax(2)
        # Sum over queries after gating by their own contexts. Commute linear
        # accumulation with slot projection without mixing different hands.
        coeff=torch.bmm(weights.flatten(1,2),gate*mask).reshape(n,k,4,12)
        return (coeff*value).sum(2)/4
class Model(nn.Module):
    def __init__(self):
        super().__init__()
        self.embed=nn.Embedding(4094,8,padding_idx=0)
        self.card=mlp(40,32,24)
        self.asset=mlp(10,16,16)
        self.enemy=mlp(59,32,24)
        self.context=mlp(40+16+24,64,48)
        self.modulate=nn.Linear(48,24)
        self.mechanism=nn.Linear(12,24)
        self.kind=nn.Embedding(NW,24)
        self.q_enemy=nn.Linear(24,24)
        self.q_global=nn.Linear(48,24)
        self.query=nn.Linear(24,24)
        self.present=Hand()
        self.hand=Hand()
        self.read=Reader()
        self.backbone=mlp(48+7*24+12+12,96,64)
        self.direct=mlp(64,48,1)
        self.interact=mlp(12+48,32,24)
        self.increment=mlp(64+24,48,1)
    def queries(self,g,en,w,mode):
        if mode=='off':w=w.clone();w[:,:,5:]=0
        elif mode=='swap':
            # Swap complete window conditions between public states while fixing g.
            w=w.clone();w[:,:,5:]=w[:,:,5:].roll(1,0)
        h=self.q_enemy(en)[:,:,None]+self.q_global(g)[:,None,None]+self.kind.weight+self.mechanism(w)
        u,v=self.query(F.silu(h)).flatten(1,2).chunk(2,-1)
        return u,torch.sigmoid(v),w[...,:1].flatten(1,2)
    def base(self,b,mode='normal'):
        c=b['cards'];e=b['e'];a=b['a']
        entity=self.card(torch.cat((lookup(self.embed,c[:,:,:4]),c[:,:,4:]),-1))
        en=self.enemy(torch.cat((lookup(self.embed,e[:,:,:5]),e[:,:,5:]),-1))*(e[:,:,:1]!=0)
        aa=self.asset(torch.cat((self.embed(a[:,:,0].long()),a[:,:,1:]),-1))*(a[:,:,:1]!=0)
        g=self.context(torch.cat((b['g'],aa.sum(1)*.25,en.sum(1)*.5),-1))
        q=self.queries(g,en,b['w'],mode)
        entity=entity*(1+.5*torch.tanh(self.modulate(g))[:,None])*(c[:,:,:1]!=0)
        # Base only uses public areas. Positions affect known top/bottom, never a sampled card.
        zone=b['zone'].long()
        m=(zone[:,:,None]==torch.arange(1,8,device=c.device)).float()
        m=m/(1+b['pos'].float().unsqueeze(2)*.25)
        sums=torch.bmm(m.transpose(1,2),entity)
        known=self.present(sums[:,:1],g)
        here=self.read(q,known)[:,0]*(zone==1).any(1,keepdim=True)
        mech=(q[0]*q[2]).sum(1)*.125
        # Global context with seven pooled zones is available to both arms.
        root=self.backbone(torch.cat((g,sums.flatten(1)*.25,mech,here),-1))
        y=self.direct(root).squeeze(1)*16
        # Cost in the newly formed hand affects only the hypothetical slot path.
        if b['hands'] is not None and b['free'].any():
            row,col=b['free'].nonzero(as_tuple=True)
            alt=c[row,col].clone();alt[:,4]=0
            fresh=self.card(torch.cat((lookup(self.embed,alt[:,:4]),alt[:,4:]),-1))
            entity=entity.clone()
            entity[row,col]=fresh*(1+.5*torch.tanh(self.modulate(g[row])))
        return y,root,g,q,entity
    def encode(self,ctx,hands,weights,marginal=False):
        _,_,g,_,entity=ctx
        # Individual instances remain independent until the masked sum.
        v=entity[torch.arange(len(g),device=g.device)[:,None,None],hands]
        u=v.sum(2)
        if marginal:u=(u*weights[:,:,None]).sum(1,keepdim=True).expand_as(u)
        return self.hand(u,g)
    def branch(self,ctx,z):
        _,root,g,q,_=ctx
        r=self.read(q,z)
        return r,self.interact(torch.cat((r,g[:,None].expand(-1,r.size(1),-1)),-1))
    def price(self,ctx,rows,weights):
        y,root,*_=ctx
        agg=(rows*weights.unsqueeze(-1)).sum(1)
        correction=self.increment(torch.cat((root,agg),1)).squeeze(1)*8
        return torch.where(weights.sum(1)>0,y+correction,y)
    def forward(self,b,marginal=False,mode='normal',weight=None,locked=None,inspect=False):
        ctx=self.base(b,mode);zero=ctx[0]
        h=b['hands']
        if h is None or not h.size(1):return zero,zero
        if weight is None:weight=torch.ones(h.shape[:2],device=h.device)
        total=weight.sum(1,keepdim=True)
        w=weight/total.clamp_min(1e-20)*b['valid'][:,None]
        z=locked if locked is not None else self.encode(ctx,h,w,marginal)
        r,v=self.branch(ctx,z)
        ans=self.price(ctx,v,w)
        if inspect:return dict(z=z,r=r,y=ans,y0=zero,q=ctx[3],weights=w,rows=v)
        return zero,ans
    def progressive(self,b):
        ctx=self.base(b);out=[ctx[0]]
        v=None;start=0
        for end in (1,4,16):
            h=b['hands'][:,start:end];z=self.encode(ctx,h,None)
            r,part=self.branch(ctx,z)
            v=part if v is None else torch.cat((v,part),1)
            out.append(self.price(ctx,v,b['valid'][:,None].expand(-1,end)/end))
            start=end
        return torch.stack(out,1)
