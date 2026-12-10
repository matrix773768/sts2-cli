"""Tensor backend for the frozen R3 battle rank head, using captured native projections."""
from collections import Counter
import json
from math import prod
import random

from inference import ASSET, BUCKETS, ROOT, measure, ordering, read, sha, write

FIELDS=((3,4,5,6,13,14,15,16),(0,1,2,5,6,7,8,9),(0,1,2,3,4,5,6,7))

class Actor:
    def __init__(self,device):
        import numpy as np
        import torch
        path=ASSET/"checkpoints/rep10a-v1/sealed-latest"
        spec=read(path/"capacity.json")
        assert sha(path/"capacity.bin")==spec["sha256"]
        assert spec["rep7b"] and spec["arm"]=="R3" and spec["reads"]==2 and spec["write"]
        assert spec["rho"]==0 and spec["battle"]
        values=np.fromfile(path/"capacity.bin",dtype="<f4")
        self.w={name:torch.from_numpy(values[offset:offset+prod(shape)].reshape(shape)).to(device)
                for name,(offset,*shape) in spec["tensors"].items() if name.startswith(
                    ("emb.","ident.","cat.","numerical.","memory.","direct_num.","tactical",
                     "logit.","future.","readout."))}
        self.identity=self.linear(self.w["emb.weight"][:6657],"ident").tanh()
        self.mask=torch.tensor([0.,1.,0.,1.,1.],device=device)

    def linear(self,x,name):
        v=x@self.w[name+".weight"]
        bias=self.w.get(name+".bias")
        return v if bias is None else v+bias

    def __call__(self,identity,form,entities,num,valid,action,bind,bound,numbers):
        import torch
        x=(self.identity[identity]+self.linear(entities,"cat")+self.linear(num,"numerical")+form).tanh()
        kv=self.linear(x,"memory.kv").tanh()
        n=kv.shape[0]
        k,v=kv.split(32,dim=-1)
        k=(k*valid[...,None]).reshape(n,-1,4,8).transpose(1,2)
        v=v.reshape(n,-1,4,8).transpose(1,2)
        matrix=(v.transpose(-2,-1)@k)/valid.sum(1).clamp_min(1).sqrt().view(-1,1,1,1)

        def memory(q):
            q=q.reshape(n,-1,4,8).transpose(1,2)
            return (q@matrix.transpose(-2,-1)).transpose(1,2).reshape(n,-1,32)

        q=self.linear(action,"memory.seed")
        for slot,name in enumerate(("memory.source","memory.target")):
            nodes=bind[...,slot,None].expand(-1,-1,64)
            projected=self.linear(x.gather(1,nodes),name)
            q=q+projected*bound[...,slot,None]
        q=q.tanh()
        q=(q+.5*self.linear(memory(self.linear(q,"memory.query").tanh()),"memory.update").tanh()).tanh()
        z=self.linear(q,"memory.write")
        key=z[...,:32].reshape(n,-1,4,8)
        key=key/key.norm(dim=-1,keepdim=True).clamp_min(1e-6)
        prev=memory(key.flatten(-2))
        delta=(z[...,32:64].tanh()-prev).reshape(n,-1,4,8)*z[...,64:68,None].sigmoid()
        query=self.linear(q,"memory.query").tanh()
        read=memory(query)+(delta*(key*query.reshape(n,-1,4,8)).sum(-1,keepdim=True)).flatten(-2)
        q=(q+.5*self.linear(read,"memory.update").tanh()).tanh()+self.linear(numbers,"direct_num")
        state=self.linear(q,"memory.output").tanh()
        return (self.linear(state,"logit")+self.linear(self.linear(state,"future")*self.mask,"readout")
                +self.linear(self.linear(q,"tactical"),"tactical_read")).squeeze(-1)

def prepare(items,np):
    en=max(len(r["kind"]) for r in items)
    ac=max(len(r["actions"]) for r in items)
    b=len(items)
    identity=np.zeros((b,en),np.int64)
    form=np.zeros((b,en,64),np.float32)
    entities=np.zeros((b,en,32),np.float32)
    num=np.zeros((b,en,72),np.float32)
    valid=np.zeros((b,en),np.float32)
    action=np.zeros((b,ac,32),np.float32)
    bind=np.zeros((b,ac,2),np.int64)
    bound=np.zeros((b,ac,2),np.float32)
    numbers=np.zeros((b,ac,72),np.float32)
    for i,r in enumerate(items):
        n=len(r["kind"]); a=len(r["actions"])
        cat=np.asarray(r["cat"],np.float32).reshape(n+a,32)
        identity[i,:n]=r["identity"]
        entities[i,:n]=cat[:n]
        action[i,:a]=cat[n:]
        form[i,:n]=np.asarray(r["form"],np.float32).reshape(n,64)
        num[i,:n]=np.asarray(r["num"],np.float32).reshape(n,72)
        valid[i,:n]=1
        roles=np.asarray(r["actions"],np.int64)[:,:2]
        bind[i,:a]=np.maximum(roles,0)
        bound[i,:a]=roles>=0
        kinds=np.asarray(r["kind"])
        for role,k in enumerate((7002,7006,7001)):
            src=roles[:,role] if role<2 else np.zeros(a,np.int64)
            nodes=np.maximum(src,0)
            mask=(src>=0)&(kinds[nodes]==k)
            values=num[i,nodes].reshape(a,24,3)[:,FIELDS[role]].reshape(a,24)
            numbers[i,:a,24*role:24*(role+1)]=values*mask[:,None]
    return (identity,form,entities,num,valid,action,bind,bound,numbers),()

def run(device):
    import numpy as np
    import torch
    src=ROOT/"actor-capture"
    samples=[]
    inputs={}
    for f in sorted(src.glob("actor-*.jsonl")):
        inputs[f.name]=dict(bytes=f.stat().st_size,sha256=sha(f))
        with f.open(encoding="utf8") as stream:
            for line in stream:
                samples.append(json.loads(line)|dict(artifact=f.name))
    assert len(samples)>=512
    assert sum(f["bytes"] for f in inputs.values())+sum(f.stat().st_size for f in
                                                        (ROOT/"capture2").glob("input-*.pkl"))<1_000_000_000
    n=len(samples)
    random.Random(39001).shuffle(samples)
    samples=samples[:768]
    model=Actor(device)
    curves={}; witnesses={}
    for width in BUCKETS:
        batches=[samples[i:i+width] for i in range(0,len(samples),width)]
        for b in batches[:min(3,len(batches))]:
            arrays,_=prepare(b,np)
            model(*(torch.from_numpy(x).to(device) for x in arrays))
        if device=="cuda":
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
        outputs,times=measure(device,model,prepare,batches)
        stats=Counter()
        for b,y in zip(batches,outputs,strict=True):
            for r,row in zip(b,y,strict=True):
                ref=np.asarray(r["y"],np.float32)
                row=row[:len(ref)]
                if ordering(stats,ref,row,ref,row,list(range(len(ref)))):
                    witnesses.setdefault(str(width),dict(file=r["artifact"],id=r["id"],
                            input_sha=inputs[r["artifact"]]["sha256"],reference=ref.tolist(),alternate=row.tolist(),
                            reference_choice=r["actions"][int(ref.argmax())][2],
                            alternate_choice=r["actions"][int(row.argmax())][2]))
        times.update(menus=len(samples),rows=sum(len(r["actions"]) for r in samples),equivalence=dict(stats),
                     peak_cuda=torch.cuda.max_memory_allocated() if device=="cuda" else None)
        curves[str(width)]=times
        print(device,width,dict(stats),flush=True)
        write("curves.json",dict(device=device,curves=curves,witnesses=witnesses,captured=n,inputs=inputs,
                                stage="native categorical sums and static projection through Actor logits"))
