"""Flat autoregressive controller. Public syntax + previously submitted actions only."""
from api import *
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
def seed_all(k):
    torch.set_num_threads(1)
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    torch.backends.cudnn.deterministic=True
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(k)
    np.random.seed(k)
class Flat(nn.Module):
    def __init__(self,dim=192,emb=48,layers=2):
        super().__init__()
        self.dim=dim
        self.entity=nn.Embedding(23,emb)
        self.misc=nn.ModuleList([nn.Embedding(n,emb) for n in SIZE[3:]])
        self.encoder=nn.Sequential(nn.Linear(7*emb,dim),nn.SiLU(),nn.Linear(dim,dim))
        self.act=nn.Embedding(NUM+1,emb)
        self.sense=nn.Embedding(3,emb)
        self.rnn=nn.GRU(dim+2*emb,dim,layers,batch_first=True)
        self.out=nn.Linear(dim,NUM)
    def encode(self,q):
        return self.encoder(torch.cat([self.entity(q[:,:3]).flatten(1)]+[m(q[:,3+j]) for j,m in enumerate(self.misc)],-1))
    def step(self,c,x,v,h=None):
        u=torch.cat((c.unsqueeze(1).expand(-1,x.shape[1],-1),self.act(x),self.sense(v)),dim=-1)
        y,h=self.rnn(u,h)
        return self.out(y),h
    def forward(self,q,sig,y):
        x=F.pad(y[:,:-1].clamp_min(0),(1,0),value=NUM)
        v=torch.where((x==LOOK).cumsum(1)>0,sig[:,None],2)
        logits=self.step(self.encode(q),x,v)[0]
        return F.cross_entropy(logits.flatten(0,1),y.flatten())
    @torch.inference_mode()
    def generate(self,qs,signals):
        device=next(self.parameters()).device
        q=torch.as_tensor(np.array([as_public(z) for z in qs]),device=device,dtype=torch.long)
        sig=torch.as_tensor(np.array(signals),device=device,dtype=torch.long).reshape(-1,1)
        c=self.encode(q)
        x=torch.full_like(sig,NUM)
        v=torch.full_like(sig,2)
        h=None;done=torch.zeros_like(x,dtype=torch.bool);words=[]
        for j in range(WIDTH):
            logits,h=self.step(c,x,v,h)
            x=logits[:,0].argmax(-1,keepdim=True)
            done|=x==STOP
            x=torch.where(done,0,x)
            words.append(x)
            if j==0:v=torch.where(x==LOOK,sig,2)
        return trunc(torch.cat(words,1).cpu().tolist())

def trunc(rows):
    return [tuple(z[:z.index(STOP)+1]) if STOP in z else tuple(z) for z in rows]
def inputs(rows,device):
    # rows are (question,bit,full instruction demonstration)
    q,s,c=zip(*rows)
    u=np.full((len(s),WIDTH),-100,np.int64)
    for i,v in enumerate(c):u[i,:len(v)]=v
    return [torch.as_tensor(np.array(v),dtype=torch.long,device=device) for v in ([as_public(a)for a in q],s,u)]
