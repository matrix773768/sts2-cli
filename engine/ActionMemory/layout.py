"""Isolated real-shape probes for dense memory construction and CPU/GPU transfer."""
from deploy import torch
from learning import Rollout,prior
from model import local_mask
import time
import numpy as np
def measure(callback,repeats=8):
    for _ in range(2):callback()
    torch.cuda.synchronize()
    t=time.perf_counter()
    for _ in range(repeats):callback()
    torch.cuda.synchronize()
    return (time.perf_counter()-t)/repeats

def probe(heads,batch):
    device="cuda"
    result={}
    heads.net.eval()
    with torch.no_grad():
        for n in (8,32,128):
            sample=batch[:n];group=torch.tensor([2 if r[9]=="C" else int(r[0][0]!=prior.COMBAT) for r in sample],device=device)
            def score():
                d=Rollout([x[1] for x in sample],"B2","cuda",True,False).select(torch.arange(n))
                # Full ragged probabilities and values returning to the CPU for actual episode drivers.
                _,p,v,_=heads.forward(d,group,1.5)
                p.exp().cpu();v.cpu()
            result[f"host_roundtrip_{n}_s"]=measure(score,4)
        if heads.arm=="R3":
            n=min(768,len(batch))
            d=Rollout([x[1] for x in batch[:n]],"B2","cuda",True,False).select(torch.arange(n))
            zone=d["ids"][d["offsets"][:len(d["owner"])]+1]
            active=torch.tensor([r[9]=="C" or r[0][0]==prior.COMBAT for r in batch[:n]],device=device)
            mask=local_mask(zone,d["groups"]%7)&active[d["owner"]]
            owner=d["owner"][mask];counts=torch.bincount(owner,minlength=n);width=int(counts.max())
            # Gather the real projected K/V from this exact public sample.
            kv=[]
            handle=heads.net.memory.kv.register_forward_hook(lambda _,a,z:kv.append(z.detach()))
            group=torch.where(active,0,1)
            heads.forward(d,group,1.5);handle.remove()
            k,v=kv[0].tanh().reshape(-1,2,4,8).unbind(1)
            off=(counts.cumsum(0)-counts)[owner]
            pos=torch.arange(len(k),device=device)-off
            def sparse():
                return torch.segment_reduce(v[:,:,:,None]*k[:,:,None,:],"sum",lengths=counts,unsafe=True)
            def dense():
                raw=k.new_zeros(n,width,4,16)
                raw[owner,pos]=torch.cat([v,k],-1)
                a,b=raw.permute(0,2,1,3).split(8,-1)
                return a.transpose(-2,-1)@b
            a=sparse();b=dense()
            result["padded_matrix"]=dict(n=n,width=width,entities=len(k),padding_ratio=n*width/len(k),
                sparse_s=measure(sparse),dense_including_pack_s=measure(dense),max_difference=float((a-b).abs().max()))
    return result
