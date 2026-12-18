"""Deterministic grouped sums. A zero/one incidence matrix replaces the scatter and gather."""
from net import *
from types import MethodType
def forward(self,table,indices,groups):
    r=table[indices.long()]
    x=self.encode(torch.cat([self.ids(r[:,:,1:4].long()).flatten(-2),r[:,:,4:]],-1))
    label=r[:,:,0].long()
    # Same padding mask and group index as Value, evaluated in FP32 with TF32 off.
    mask=(label.unsqueeze(-1)==torch.arange(groups,device=label.device))&(indices!=0).unsqueeze(-1)
    M=mask.to(x.dtype)
    Mt=M.transpose(1,2)
    pooled=torch.bmm(Mt,x)/5
    local=torch.cat([x,torch.bmm(M,pooled)],dim=-1)
    p=torch.bmm(Mt[:,:1],self.player(local))[:,0]/5
    e=torch.bmm(Mt[:,1:],self.enemy(local))/2
    alive=mask.any(1)[:,1:,None]
    each=self.read(torch.cat((e,e.sum(1,keepdim=True).expand_as(e)/3,p[:,None].expand_as(e)),-1))
    return self.head(torch.cat([p,(each*alive).sum(1)],1)).flatten()
def efficient(m):
    m.forward=MethodType(forward,m)
    return m
