"""Bounded CPU auxiliary learning, ragged batch timing and weight export."""
import ctypes
import gzip
import hashlib
import json
import os
import platform
import sys
import time
from pathlib import Path
import numpy as np
import torch
from torch.nn import functional as F
from network import Network,Record,collate

def save(path,x):
    path.write_bytes((json.dumps(x,indent=2,allow_nan=False)+"\n").encode())
def summary(times):
    t=np.array(times,dtype=np.float64)
    return dict(n=len(t),p50_ns=int(np.median(t)),p95_ns=int(np.percentile(t,95)),mean_ns=int(t.mean()))
def peak():
    if os.name!="nt":
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    class Counter(ctypes.Structure):
        _fields_=[("cb",ctypes.c_uint32),("faults",ctypes.c_uint32),("peak",ctypes.c_size_t),("rest",ctypes.c_size_t*7)]
    c=Counter();c.cb=ctypes.sizeof(c)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(c),c.cb):
        raise OSError("GetProcessMemoryInfo")
    return c.peak
def objectives(net,records):
    d=collate(records,net.mode=="C");y=torch.tensor(np.concatenate([r.labels for r in records]))
    mask=y[:,0]>-90
    _,_,_,pred=net(d)
    return pred[mask],y[mask]
@torch.no_grad()
def evaluate(net,records):
    net.eval()
    pred,y=objectives(net,records)
    real=y[:,1].bool();cls=pred[:,1]>=0
    pos=(cls&real).sum().item();neg=(~cls&~real).sum().item()
    return dict(action_labels=len(y),positives=int(real.sum()),negatives=int((~real).sum()),
                cost_mae=float((pred[:,0]-y[:,0]).abs().mean()*4),event_bce=float(F.binary_cross_entropy_with_logits(pred[:,1],y[:,1])),
                balanced_accuracy=0.5*(pos/int(real.sum())+neg/int((~real).sum())),correct_positive=pos,correct_negative=neg)
def smoke(net,opt,records):
    # Synthetic returns and advantages exercise the PPO interfaces only.
    net.train();d=collate(records,net.mode=="C");idxs=[];off=0
    for r in records:
        idxs.append(off+r.m//2);off+=r.m
    _,lp,val,_=net(d);select=torch.tensor(idxs)
    adv=torch.linspace(-1.,1.,len(records));task=torch.arange(len(records))%2
    ratio=(lp[select]-lp[select].detach()).exp()
    loss=-torch.minimum(ratio*adv,ratio.clamp(.8,1.2)*adv).mean()+F.mse_loss(val[torch.arange(len(task)),task],adv)
    opt.zero_grad(set_to_none=True);loss.backward()
    norms={k:float(net.heads.grad[j].norm()) for j,k in enumerate(("actor","task_A_value","task_C_value"))}
    assert min(norms.values())>0
    norms["shared_embedding"]=float(net.emb.grad.norm());opt.step()
    return norms
def training(net,train,held):
    rng=np.random.default_rng(73031)
    opt=torch.optim.Adam(net.parameters(),lr=.003)
    before=evaluate(net,held)
    times={k:[] for k in ("forward_loss","backward","update")}
    for step in range(200):
        rs=[train[i] for i in rng.choice(len(train),12,replace=False)]
        d=collate(rs,net.mode=="C");target=torch.tensor(np.concatenate([r.labels for r in rs]));mask=target[:,0]>-90
        net.train();opt.zero_grad(set_to_none=True)
        t=time.perf_counter_ns();_,_,_,aux=net(d);aux=aux[mask];y=target[mask]
        loss=F.smooth_l1_loss(aux[:,0],y[:,0])+F.binary_cross_entropy_with_logits(aux[:,1],y[:,1])
        t1=time.perf_counter_ns();loss.backward();t2=time.perf_counter_ns();opt.step();t3=time.perf_counter_ns()
        if step>9:
            for k,v in zip(times,(t1-t,t2-t1,t3-t2)):times[k].append(v)
    smoke_grad=smoke(net,opt,train[:8])
    return dict(steps=200,batch=12,held_before=before,train_after=evaluate(net,train),held_after=evaluate(net,held),
                smoke_grad_norm=smoke_grad,step_cost={k:summary(v) for k,v in times.items()})
@torch.no_grad()
def bench(net,panel):
    net.eval();benchmarks={}
    for size in (1,8,32):
        chunks=[panel[i:i+size] for i in range(0,len(panel),size)]
        staged=[collate(c,net.mode=="C") for c in chunks]
        prep=[];forward=[];rates=[]
        for epoch in range(6):
            t_start=time.perf_counter_ns()
            for c in staged:net(c)
            elapsed=time.perf_counter_ns()-t_start
            for c in chunks:
                t=time.perf_counter_ns();d=collate(c,net.mode=="C");t1=time.perf_counter_ns();net(d);t2=time.perf_counter_ns()
                if epoch>0 and len(c)==size:prep.append(t1-t);forward.append(t2-t1)
            if epoch>0:rates.append(len(panel)*1e9/elapsed)
        benchmarks[size]=dict(full_batch_forward=summary(forward),collate=summary(prep),whole_panel_states_s=float(np.median(rates)))
    return benchmarks
@torch.no_grad()
def reference(net,records):
    net.eval();result=[]
    for i in range(0,len(records),16):
        batch=records[i:i+16];logits,lp,values,aux=net(collate(batch,net.mode=="C"));offset=0
        for j,r in enumerate(batch):
            z=slice(offset,offset+r.m);offset+=r.m
            prob=lp[z].exp()
            if r.m:assert abs(float(prob.sum())-1)<2e-6
            result.append(dict(name=r.name,logits=logits[z].tolist(),prob=prob.tolist(),values=values[j].tolist(),aux=aux[z].flatten().tolist()))
    return result
def contrast(outputs,mode):
    lut={o["name"]:np.array(o["logits"]+o["values"]+o["aux"]) for o in outputs}
    delta=lambda x,y:float(np.max(np.abs(lut[x]-lut[y])))
    def pair(x,y):return [x,y,delta(x,y)]
    pairs=[pair(x,y) for x,y in [("base","block"),("base","instance"),("base","ownership"),("top","discard"),("discard","exhaust"),("reward_1","reward_2"),("base","missing_preview"),("visible","hidden_draw"),("visible","future_rng")]]
    assert all(z[2]>1e-6 for z in pairs[:6])
    assert (pairs[6][2]<1e-5 if mode=="A" else pairs[6][2]>1e-5)
    assert max(x[2] for x in pairs[7:])<1e-5
    output={o["name"]:o for o in outputs}
    for k in ("logits","prob","aux"):
        columns=2 if k=="aux" else 1
        x=np.reshape(output["base"][k],(-1,columns))
        y=np.reshape(output["menu_reversed"][k],(-1,columns))
        assert np.max(np.abs(x[::-1]-y))<1e-5
    assert np.max(np.abs(np.array(output["base"]["values"])-output["menu_reversed"]["values"]))<1e-5
    pairs.append(pair("base","block_plus_five"))
    return pairs
def main():
    work,out=map(Path,sys.argv[1:]);torch.set_num_threads(1);torch.set_num_interop_threads(1)
    blob=json.loads((work/"dataset.json").read_bytes())
    rows=blob["rows"];mask=np.array([r[1] for r in rows],dtype=np.int64);records=[Record(r,mask) for r in blob["records"]]
    panel=[r for r in records if r.group=="frozen"];grid=[r for r in records if r.group=="grid"]
    train=[r for r in grid if not r.held];held=[r for r in grid if r.held]
    pairs=lambda rs:{tuple(r.name.split("/")[1:3]) for r in rs}
    assert pairs(train).isdisjoint(pairs(held)) and len(pairs(held))==8
    report=dict(torch=torch.__version__,cpu=os.environ.get("PROCESSOR_IDENTIFIER",platform.machine()),threads=1,cuda=torch.cuda.is_available(),
        train_states=len(train),held_states=len(held),held_pairs=sorted(pairs(held)),cases=len(records),frozen=len(panel))
    refs={}
    for mode in "ABC":
        torch.manual_seed(3137);net=Network(mode,rows)
        result=training(net,train,held);net.eval()
        refs[mode]=reference(net,records);result["contrasts"]=contrast(refs[mode],mode)
        result["torch_cpu"]=bench(net,panel)
        result["parameters"]=sum(p.numel() for p in net.parameters());result["trainable_static_grad_check"]=None
        if mode!="A":
            net.train();net.zero_grad();test=collate([train[0]],mode=="C");net(test)[3].sum().backward()
            norm=float(net.emb.grad[14000:].norm());assert norm>0;result["trainable_static_grad_check"]=norm
            ids=test["static"]
            exact=net.static_vectors()[ids]
            selected=net.lookup_static(ids)
            torch.testing.assert_close(exact,selected)
            grads=[torch.autograd.grad(x.sum(),net.emb)[0] for x in (exact,selected)]
            torch.testing.assert_close(grads[0],grads[1])
            net.eval()
            with torch.no_grad():
                cache=net.static_vectors();old=net.emb[14000].clone();net.emb[14000].add_(.1)
                new=net.static_vectors();assert new is not cache and not torch.equal(new,cache)
                net.emb[14000].copy_(old);assert torch.equal(net.static_vectors(),cache)
        payload=net.export(blob["key"]);(work/(mode+".bin")).write_bytes(payload)
        archive=out/(mode+".bin.gz")
        archive.write_bytes(gzip.compress(payload,compresslevel=5,mtime=0))
        assert gzip.decompress(archive.read_bytes())==payload
        result["weights_sha256"]=hashlib.sha256(payload).hexdigest();result["weights_bytes"]=len(payload)
        report[mode]=result
        print(mode,result["held_after"],flush=True)
    report["process_peak_working_set_bytes"]=peak();save(out/"learning.json",report);save(work/"reference.json",refs)
if __name__=="__main__":main()
