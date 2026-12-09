"""BV64 has one construction self-attention and two conditional outputs."""
import torch
from torch import nn
import torch.nn.functional as F

from bv_features import CATS, ENTITY_NUM, QUERY_CTX, RES_NUM
from enemy_features import ENEMY_NUM

D=64


class BuildEncoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.ids=nn.Embedding(4096,24,padding_idx=0)
        self.kind=nn.Embedding(CATS,8)
        self.record_tokens=nn.Embedding(1024,8,padding_idx=0)
        self.record=nn.Sequential(nn.Linear(5*8+5,24),nn.SiLU(),nn.Linear(24,16))
        self.entity=nn.Sequential(nn.Linear(24+8+ENTITY_NUM+16,D),nn.LayerNorm(D),nn.SiLU())
        self.qkv=nn.Linear(D,3*D)
        self.residual=nn.Linear(D,D)
        self.norm=nn.LayerNorm(D)

    def encode_build(self,build):
        kind,ids,nums,rids,rnums,_,mask=build
        # Records are fused independently; later pooling cannot exchange roles
        # between two records such as draw-on-exhaust and block-on-HP-loss.
        shape=rids.shape
        records=self.record(torch.cat((self.record_tokens(rids).reshape(*shape[:-1],40),rnums),-1))
        record_mask=(rids[...,0]!=0).unsqueeze(-1)
        records=(records*record_mask).sum(-2)
        h=self.entity(torch.cat((self.ids(ids).sum(-2)*.35,self.kind(kind),nums,records),-1))
        q,k,v=self.qkv(h).chunk(3,-1)
        score=(q@k.transpose(-2,-1))*D**-.5
        attn=score.masked_fill(~mask[:,None,:],-torch.inf).softmax(-1)
        z=self.norm(h+self.residual(attn@v))*mask.unsqueeze(-1)
        group=F.one_hot(kind,CATS).transpose(1,2).to(z.dtype)*mask[:,None,:]
        quantity=group.sum(-1)
        total=group@z
        averages=total/quantity.clamp_min(1).unsqueeze(-1)
        return z,mask,torch.cat(((total/10).flatten(1),averages.flatten(1),quantity/10),-1)

    def encode_resources(self,build):
        res,mask=build[-2:]
        total=(res*mask.unsqueeze(-1)).sum(-2)
        return torch.cat((total/8,total/mask.sum(-1).clamp_min(1).unsqueeze(-1)),-1)

    def read_build(self,encoded,resources,q):
        z,mask,summary=encoded
        k=self.reader_key(z)
        v=self.reader_value(z)
        logits=(q@k.transpose(1,2))*D**-.5
        weights=logits.masked_fill(~mask[:,None,:],-torch.inf).softmax(-1)
        attn=weights@v
        gate=torch.sigmoid(logits)*mask[:,None,:]
        pooled=(gate@v)/8
        repeats=q.shape[1]
        return self.fuse(torch.cat((q,attn,pooled,summary[:,None,:].expand(-1,repeats,-1),
                                   resources[:,None,:].expand(-1,repeats,-1)),-1))


class BV64(BuildEncoder):
    def __init__(self):
        super().__init__()
        self.enemy=nn.Sequential(nn.Linear(24+ENEMY_NUM,48),nn.SiLU(),nn.Linear(48,32))
        self.encounter=nn.Sequential(nn.Linear(24+32*3+4+QUERY_CTX,D),nn.SiLU(),nn.Linear(D,D))
        self.reader_key=nn.Linear(D,D)
        self.reader_value=nn.Linear(D,D)
        self.fuse=nn.Sequential(nn.Linear(D*3+(2*D+1)*CATS+2*RES_NUM,96),
                                nn.LayerNorm(96),nn.SiLU(),nn.Linear(96,48),nn.SiLU())
        self.death=nn.Linear(48,1)
        self.loss=nn.Linear(48,1)

    def score_queries(self,encoded,resources,query):
        qtag,tag,num,roster,context=query
        active=tag[...,0]!=0
        e=self.enemy(torch.cat((self.ids(tag).sum(-2)*.4,num),-1))
        mass=num[...,4:5]*active.unsqueeze(-1)
        esum=(e*mass).sum(-2)
        eavg=esum/mass.sum(-2).clamp_min(1.e-6)
        emax=e.masked_fill(~active.unsqueeze(-1),-torch.inf).amax(-2)
        emax=torch.where(torch.isfinite(emax),emax,0.)
        q=self.encounter(torch.cat((self.ids(qtag),esum,eavg,emax,roster,context),-1))
        h=self.read_build(encoded,resources,q)
        return torch.cat((self.death(h),self.loss(h)),-1)

    def multi(self,build,queries):
        return self.score_queries(self.encode_build(build),self.encode_resources(build),queries)

    def forward(self,build,query):
        return self.multi(build,tuple(x.unsqueeze(1) for x in query)).squeeze(1)


def objective(prediction,z,h,y):
    death=F.binary_cross_entropy_with_logits(prediction[:,0],z)
    survive=1-z
    squared=((prediction[:,1]-(h-y)/20).square()*survive).sum()
    damage=squared/survive.sum().clamp_min(1)
    return death+damage,death,damage


def derived(prediction,h):
    p=prediction[:,0].sigmoid()
    loss=prediction[:,1]*20
    return p,loss,(1-p)*(h-loss)
