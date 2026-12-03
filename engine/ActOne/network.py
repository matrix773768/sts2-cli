"""Shared entities, independent Boss and node reads, and reverse DAG recurrence."""
import time
import torch
from torch import nn
import torch.nn.functional as F
from features import batch
D=24
def packed(items,device):
    return [torch.from_numpy(a).to(device) for a in batch(items)]
class Value(nn.Module):
    def __init__(self):
        super().__init__()
        self.tokens=nn.Embedding(4096,D,padding_idx=0)
        self.numeric=nn.Linear(25,D)
        self.message=nn.Linear(D,3*D)
        self.mix=nn.Linear(2*D,D)
        self.goal=nn.Linear(16,D)
        self.keys=nn.Linear(D,D)
        self.boss_read=nn.Linear(2*D+8,D)
        self.room=nn.Embedding(10,D,padding_idx=0)
        self.query=nn.Linear(3*D+8+3,D)
        self.node_key=nn.Linear(D,D)
        self.node=nn.Linear(3*D,D)
        self.successor=nn.Linear(D,D,bias=False)
        self.head=nn.Sequential(nn.Linear(9*D+11,48),nn.SiLU(),nn.Linear(48,1))
    def forward(self,t,n,g,mp,adj,res,boss,moves,phase,profile=None):
        def stamp(key):
            if profile is not None:
                if t.is_cuda:torch.cuda.synchronize()
                profile.append((key,time.perf_counter_ns()))
        stamp("start")
        x=self.tokens(t).sum(2)*0.4+self.numeric(n)
        q,k,v=self.message(x).chunk(3,-1)
        mask=g==3
        def read(q,k,v):
            weights=(q@k.transpose(1,2)*D**-0.5).masked_fill(mask[:,None],-1e4).softmax(-1)
            return weights@v
        z=x+torch.tanh(self.mix(torch.cat([x,read(q,k,v)],-1)))
        group=F.one_hot(g.long(),4)[:,:,:3].to(z.dtype).transpose(1,2)
        count=group.sum(2);sums=group@z
        build=torch.cat([(sums/10).flatten(1),(sums/count.clamp_min(1)[:,:,None]).flatten(1),count/10],1)
        stamp("entities")
        goal=self.tokens(boss)+self.goal(moves)
        goalread=read(goal[:,None],self.keys(z),z).squeeze(1)
        zb=torch.tanh(self.boss_read(torch.cat([goal,goalread,res],1)))
        stamp("boss")
        B,L,W,_=mp.shape;rooms=mp.flatten(1,2);r=self.room(rooms[:,:,0].long())
        ph=self.tokens(phase)
        ctx=torch.cat([zb,ph,res],1)[:,None].expand(-1,L*W,-1)
        nq=torch.tanh(self.query(torch.cat([r,rooms[:,:,1:4],ctx],2)))
        cv=read(nq,self.node_key(z),z)
        node=self.node(torch.cat([nq,cv,zb[:,None].expand_as(cv)],2)).reshape(B,L,W,D)
        stamp("node_read")
        m=torch.zeros_like(node[:,0])
        for i in range(L-1,-1,-1):
            m=torch.tanh(node[:,i]+self.successor(adj[:,i]@m))
        roots=mp[:,0,:,6:7]
        zm=(roots*m).sum(1)/roots.sum(1).clamp_min(1)
        stamp("dag")
        logit=self.head(torch.cat([build,zb,zm,ph,res],1)).flatten()
        stamp("head")
        return logit
