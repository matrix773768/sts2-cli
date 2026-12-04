"""Shallow public-entity actor with conditional use and target heads."""
from joint_features import IDS,NUM
import torch
from torch import nn
from torch.nn import functional as F

def mlp(n,h,out):
    return nn.Sequential(nn.Linear(n,h),nn.SiLU(),nn.Linear(h,out))

class Actor(nn.Module):
    def __init__(self):
        super().__init__()
        self.identity=nn.Embedding(IDS,12,padding_idx=0)
        self.entity=mlp(NUM*13,64,48)
        self.interact=mlp(96,56,48)
        self.hand=mlp(144,64,48)
        self.enemy=mlp(96,56,48)
        self.read_card=nn.Linear(48,16)
        self.read_foe=nn.Linear(48,16)
        self.use=nn.Linear(48,1)
        self.pick_given=nn.Linear(48,16)
        self.pick_context=nn.Linear(48,16)
        self.target_q=nn.Linear(48,24)
        self.target_k=nn.Linear(48,24)
        self.target_set=nn.Linear(48,24)
        self.target_prev=nn.Linear(48,12)
        self.target_prev_card=nn.Linear(48,12)
        self.target_prev_enemy=nn.Linear(48,12)
        self.turn_order=nn.Linear(48,16)
        self.order_other=nn.Linear(48,16)
        self.order_bias=nn.Linear(48,1)
    def forward(self,r,g,h,e):
        ids=r[:,:,:NUM].long();valid=ids[:,:,0]!=0
        numeric=r[:,:,NUM:]
        magnitude=numeric.abs()
        # Dead slots and unusual public counters can carry engine sentinels.
        # Preserve sign and rank while tempering their scale.
        numeric=numeric.sign()*(magnitude.clamp_max(4)+(magnitude-4).clamp_min(0).log1p())
        x=self.entity(torch.cat((self.identity(ids).flatten(2),numeric),2))
        b,n,d=x.shape;groups=e.shape[1]+1
        def pool(v):
            return v.new_zeros((b,groups,v.shape[-1])).scatter_add_(1,g[:,:,None].expand(-1,-1,v.shape[-1]),v*valid[:,:,None])
        counts=pool(x.new_ones((b,n,1))).clamp_min(1)
        local=pool(x)/counts
        z=self.interact(torch.cat((x,local.gather(1,g[:,:,None].expand(-1,-1,d))),2))
        ctx=pool(z)/counts
        def at(index):
            return z.gather(1,index.clamp_min(0)[:,:,None].expand(-1,-1,d))
        pl=ctx[:,:1]
        foes=self.enemy(torch.cat((at(e),ctx[:,1:]),2))
        current=at(h)
        alive=(e>=0)&(r[:,:,14].gather(1,e.clamp_min(0))>0)
        logits=(self.read_card(current)@self.read_foe(foes).transpose(1,2))*.25
        weights=logits.masked_fill(~alive[:,None],-1e4).softmax(-1)*alive[:,None]
        context=weights@foes
        hand=self.hand(torch.cat((current,pl.expand_as(current),context),2))
        use=self.use(hand).squeeze(-1)
        pair=(self.pick_given(hand)@self.pick_context(hand).transpose(1,2))*.25
        target=(self.target_q(hand)@self.target_k(foes).transpose(1,2))*.20
        bias=self.order_bias(hand)
        order=(self.turn_order(hand)@self.order_other(hand).transpose(1,2))*.25
        return hand,foes,alive,use,pair,target,order-order.transpose(1,2)+bias-bias.transpose(1,2)
    def condition(self,outputs,chosen,previous):
        hand,foes,alive,_,_,target,_=outputs
        mass=chosen.sum(1,keepdim=True).clamp_min(1)
        summary=(chosen[:,:,None]*hand).sum(1)/mass
        bound=previous.clamp_min(0)
        keys=self.target_k(foes)
        extra=(self.target_set(summary)[:,None]@keys.transpose(1,2))*.2
        presence=F.one_hot(bound,foes.shape[1]).to(hand.dtype)*(previous>=0)[:,:,None]
        assigned=presence.transpose(1,2)@self.target_prev_card(hand)
        overlap=(self.target_prev(hand)@((assigned+self.target_prev_enemy(foes))*presence.sum(1)[:,:,None]).transpose(1,2))*.23
        return (target+extra+overlap).masked_fill(~alive[:,None],-1e4)

def objective(net,inputs,order,target,metrics=False):
    result=net(*inputs)
    h=inputs[2];hand=h>=0
    _,_,alive,u,joint,t,p=result
    used=(order>=0)&hand
    tm=(target>=0)&used&alive.gather(1,target.clamp_min(0))
    pm=used[:,:,None]&used[:,None,:]&(order[:,:,None]<order[:,None,:])
    loss=lambda x,m:(x*m).sum()/m.sum().clamp_min(1)
    use=loss(F.binary_cross_entropy_with_logits(u,used.float(),reduction="none"),hand)
    # Learn both inclusion and exclusion conditioned on a deterministic prefix of
    # card slots. Each condition is computed from actual revealed labels in training only.
    k=h.shape[1];idx=torch.arange(k,device=h.device)
    known=(idx[None,:]<idx[:,None])[None]&hand[:,None,:]
    centered=torch.where(used,1.,-1.)
    cond=u+((joint*centered[:,None])*known).sum(-1)/known.sum(-1).clamp_min(1).sqrt()
    coupling=loss(F.binary_cross_entropy_with_logits(cond,used.float(),reduction="none"),hand)
    targets=[]
    for i in range(k):
        prior=(order>=0)&(order<order[:,i:i+1])
        t_i=net.condition(result,used.float(),target.masked_fill(~prior,-1))[:,i]
        targets.append(t_i)
    t=torch.stack(targets,1)
    target_loss=loss(-t.log_softmax(-1).gather(2,target.clamp_min(0)[:,:,None]).squeeze(-1),tm)
    order_loss=loss(F.softplus(-p),pm)
    total=use+.5*coupling+target_loss+order_loss
    if not metrics:return total
    return torch.stack((total,use,coupling,target_loss,order_loss,
        (((u>=0)==used)|~hand).all(1).float().mean(),
        (((u>=0)==used)&hand).sum()/hand.sum().clamp_min(1),
        ((t.argmax(-1)==target)&tm).sum()/tm.sum().clamp_min(1),
        ((p>0)&pm).sum()/pm.sum().clamp_min(1)))
