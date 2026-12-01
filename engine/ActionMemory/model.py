"""Two fixed action-conditioned reads over explicitly local combat entities."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"RunLearning"))
import learning
from learning import torch,nn,F,Heads

def local_mask(zone,group):
    return ((group>=3)&(group<=5)) | (zone==7054) | (zone==7056) | (zone==7057) | (zone==7058)

class ActionMemory(nn.Module):
    def __init__(self,arm):
        super().__init__()
        self.arm=arm
        self.seed=nn.Linear(32,64)
        self.source=nn.Linear(64,64,bias=False)
        self.target=nn.Linear(64,64,bias=False)
        self.kv=nn.Linear(64,64)
        self.query=nn.Linear(64,32)
        self.update=nn.Linear(32,64)
        self.output=nn.Linear(64,64,bias=False)
        nn.init.zeros_(self.output.weight)
        if arm=="R3":
            self.write=nn.Linear(64,68)
        self.rounds=2
        self.writing=True

    def forward(self,entity,candidate,owner,ao,src,tgt,mask,size):
        local=F.pad(entity*mask[:,None],(0,0,1,0))
        q=(self.seed(candidate)+self.source(local[src+1])+self.target(local[tgt+1])).tanh()
        rows=entity[mask]
        owner=owner[mask]
        count=torch.bincount(owner,minlength=size)
        scale=count.clamp_min(1).float().rsqrt()
        k,v=self.kv(rows).tanh().reshape(-1,2,4,8).unbind(1)
        if self.arm=="R1":
            lens=count[ao]
            acts=torch.repeat_interleave(torch.arange(len(q),device=q.device),lens)
            begins=count.cumsum(0)-count
            e=(begins[ao]-(lens.cumsum(0)-lens))[acts]+torch.arange(len(acts),device=q.device)
        else:
            pairs=v[:,:,:,None]*k[:,:,None,:]
            matrix=torch.segment_reduce(pairs,"sum",lengths=count,unsafe=True)
            memory=(matrix*scale[:,None,None,None])[ao]
        delta=None
        for t in range(self.rounds):
            query=self.query(q).tanh().reshape(-1,4,8)
            if self.arm=="R1":
                gates=((query[acts]*k[e]).sum(-1)*(8**-.5)).sigmoid()
                read=torch.segment_reduce(gates[:,:,None]*v[e],"sum",lengths=lens,unsafe=True)*scale[ao,None,None]
            else:
                read=(memory@query[...,None]).squeeze(-1)
                if delta is not None:
                    read=read+delta*(key*query).sum(-1,keepdim=True)
            q=(q+.5*self.update(read.flatten(1)).tanh()).tanh()
            if self.arm=="R3" and self.writing and t+1<self.rounds:
                z=self.write(q)
                key=F.normalize(z[:,:32].reshape(-1,4,8),dim=-1,eps=1e-6)
                value=z[:,32:64].tanh().reshape(-1,4,8)
                eta=z[:,64:].sigmoid()[:,:,None]
                delta=eta*(value-(memory@key[...,None]).squeeze(-1))
        return self.output(q)

class TacticalHeads(Heads):
    def __init__(self,net,arm):
        super().__init__(net)
        self.arm=arm
        if arm!="R0":
            with torch.random.fork_rng(devices=[]):
                torch.random.default_generator.manual_seed(609812)
                net.memory=ActionMemory(arm).cuda()

    def forward(self,d,group,temperature):
        if self.arm!="R0":
            n=len(d["owner"])
            zone=d["ids"][d["offsets"][:n]+1]
            mask=local_mask(zone,d["groups"]%7)&(group[d["owner"]]!=1)
            sparse=F.embedding_bag(d["ids"],self.net.emb.weight,d["offsets"],mode="sum",
                                   per_sample_weights=d["weights"],include_last_offset=True)
            # Player's public gold is field 8. The local branch has no run root or map context.
            num=d["num"].clone()
            num[zone==7041,24:27]=0
            ident,mech=self.net.static(d["identity"],d["static"])
            entity=(ident+self.net.cat(sparse[:n])+self.net.numerical(num)+self.net.mechanism(mech)).tanh()
            self.residual=self.net.memory(entity,sparse[n:],d["owner"],d["action_owner"],d["src"],d["tgt"],mask,d["size"])
        return super().forward(d,group,temperature)

    def actor(self,module,args,out):
        if self.arm!="R0":
            out=out+self.residual
        return super().actor(module,args,out)
