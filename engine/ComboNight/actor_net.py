"""Turn-level instance, conditional target and antisymmetric order model; UID fields never enter forward."""
from identity import *
import numpy as np,torch
from torch import nn
from torch.nn import functional as F
class Actor(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb=nn.Embedding(2048,12,padding_idx=0)
        self.card=nn.Sequential(nn.Linear(45,32),nn.SiLU(),nn.Linear(32,32))
        self.enemy=nn.Sequential(nn.Linear(30,24),nn.SiLU(),nn.Linear(24,24))
        self.mech=nn.Sequential(nn.Linear(100,48),nn.SiLU(),nn.Linear(48,32))
        self.instance=nn.Sequential(nn.Linear(64,40),nn.SiLU(),nn.Linear(40,32))
        self.use=nn.Linear(32,1);self.tq=nn.Linear(32,16);self.tk=nn.Linear(24,16)
        self.rank=nn.Linear(32,1);self.before=nn.Linear(32,8);self.after=nn.Linear(32,8)
        self.register_buffer("cs",torch.tensor([5,4,4,18,14,2,3,2,1.]))
        self.register_buffer("es",torch.tensor([60,60,20,15,3,4.]))
        self.register_buffer("gs",torch.tensor([80,80,4,20,12,8,12,12,5,5,3,20.]))
    def forward(self,c,e,g):
        cm=c[:,:,0]!=0;em=e[:,:,0]!=0
        x=self.card(torch.cat([self.emb(c[:,:,:3].long()).flatten(-2),c[:,:,3:]/self.cs],-1))
        en=self.enemy(torch.cat([self.emb(e[:,:,:2].long()).flatten(-2),e[:,:,2:]/self.es],-1))
        def mean(x,m):return (x*m.unsqueeze(-1)).sum(1)/m.sum(1).clamp_min(1)[:,None]
        ctx=self.mech(torch.cat([g/self.gs,mean(x,cm&(c[:,:,3]==0)),mean(x,cm&(c[:,:,3]!=0)),mean(en,em)],-1))
        x=self.instance(torch.cat([x,ctx.unsqueeze(1).expand(-1,c.shape[1],-1)],-1))
        t=(self.tq(x)@self.tk(en).transpose(1,2))*.25
        r=self.rank(x);raw=(self.before(x)@self.after(x).transpose(1,2))*.35
        return self.use(x).squeeze(-1),t.masked_fill(~(em&(e[:,:,2]>0))[:,None,:],-1e4),r-r.transpose(1,2)+raw-raw.transpose(1,2)
class ActorScore:
    def __init__(self,path):
        self.net=Actor().eval();self.net.load_state_dict(torch.load(path,map_location="cpu",weights_only=False)["model"])
    @torch.inference_mode()
    def predict(self,b):
        if not b["c"]:return np.empty(0),np.empty((0,len(b["e"]))),np.empty((0,0))
        c,e,g=[torch.tensor([z],dtype=torch.float32) for z in (b["c"],b["e"] or [[0]*8],b["g"])]
        u,t,p=self.net(c,e,g);return u[0].numpy(),t[0,:,:len(b["e"])].numpy(),p[0].numpy()
