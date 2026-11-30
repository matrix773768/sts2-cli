"""Ragged directed entity-to-channel-to-entity propagation shared across rounds."""
from pathlib import Path
import sys
import numpy as np
import torch
from torch import nn
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"EntityNetwork"))
import network as base

class Network(base.Network):
    def __init__(self,rows,kinds,rounds=2):
        super().__init__("B",rows)
        self.rounds=rounds
        self.gain=nn.Parameter(.65+.1*torch.randn(kinds,base.H))
        self.offset=nn.Parameter(.05*torch.randn(kinds,base.H))
        self.free_scale=nn.Parameter(torch.ones(1))

    def propagate(self,x,d,drop=None):
        s,h,c=d["gs"].T
        e,k=d["gr"].T
        count=len(d["gk"])
        if not count:return x
        z=base.aggregate(x[s]*c[:,None],h,count)/d["sender_mass"]
        msg=(z*self.gain[d["gk"]]+self.offset[d["gk"]]).tanh()
        if drop is not None:msg=msg*drop[:,None]
        return x+.5*base.aggregate(msg[k],e,len(x))/d["receiver_norm"]

    def interact(self,x,d):
        r,s=d["free_r"],d["free_s"]
        if len(r):
            score=(x[r,:16]*x[s,:16]).sum(1)*self.free_scale*.25
            w=base.normalized(score,r,len(x)).exp()
            free=base.aggregate(w[:,None]*x[s,:16],r,len(x))
            x=x+.5*torch.nn.functional.pad(free,(0,16))
        for _ in range(self.rounds):x=self.propagate(x,d)
        return x

    def export_extra(self,key):
        return b"REP3B001"+key.encode()+b"".join(v.detach().cpu().numpy().astype("<f4").tobytes()
            for v in (self.gain,self.offset,self.free_scale))

def collate(records,mode):
    d=base.collate(records,mode=="C")
    if mode!="plus":return d
    node=hub=0
    send=[];recv=[];kind=[];r=[];s=[]
    for rec in records:
        gs,gr,gk=rec.graph
        send.append(gs+np.array([node,hub,0]))
        recv.append(gr+np.array([node,hub]))
        kind.append(gk)
        focus=rec.focus+node
        r.append(np.repeat(focus,len(focus)))
        s.append(np.tile(focus,len(focus)))
        hub+=len(gk);node+=rec.n
    for k,v in (("gs",send),("gr",recv),("gk",kind),("free_r",r),("free_s",s)):
        d[k]=torch.from_numpy(np.concatenate(v))
    sender=d["gs"]
    d["sender_mass"]=torch.zeros(hub).index_add_(0,sender[:,1],sender[:,2].float()).clamp_min(1)[:,None]
    d["receiver_norm"]=torch.bincount(d["gr"][:,0],minlength=node).clamp_min(1).float().sqrt()[:,None]
    return d
