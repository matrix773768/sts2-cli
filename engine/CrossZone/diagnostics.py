"""Independent incidence-matrix reference, event ablation and memory accounting."""
import ctypes
import json
import time
import numpy as np
import torch
from verify import WORK,EXP,HERE,REPO,save,record,model,collate,percent

def peak():
    class Info(ctypes.Structure):
        _fields_=[("cb",ctypes.c_uint32),("faults",ctypes.c_uint32),("peak",ctypes.c_size_t),("rest",ctypes.c_size_t*7)]
    i=Info();i.cb=ctypes.sizeof(i)
    assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(i),i.cb)
    return i.peak
def dense_inputs(d,n):
    s,h,c=d["gs"].T;e,k=d["gr"].T
    a=torch.zeros((len(d["gk"]),n))
    b=torch.zeros((n,len(d["gk"])))
    a.index_put_((h,s),c.float(),accumulate=True);a/=d["sender_mass"]
    b.index_put_((e,k),torch.ones_like(k,dtype=torch.float32),accumulate=True);b/=d["receiver_norm"]
    return a,b
def scope_size(r):
    s,e,k=r.graph
    return dict(entities=r.n,incidence=len(s)+len(e),hubs=len(k),participants=len(set(s[:,0])|set(e[:,0])|set(r.focus)),
                retained_graph_bytes=len(s)*12+len(e)*8+len(k)*2,
                rust_round_scratch_bytes=(len(k)+r.n)*128+len(k)*4+r.n*8,
                free_pairs=len(r.focus)**2)
@torch.no_grad()
def main():
    torch.set_num_threads(1)
    db=json.loads((WORK/"dataset.json").read_bytes())
    mask=np.array([r[1] for r in db["rows"]])
    rs={r["name"]:record(r,mask) for r in db["records"]}
    net=model("P2",db);net.eval()
    out={"fixtures":{},"event_cut":{}}
    for tag in ["five","deck_synergy","stress"]:
        r=rs[tag];d=collate([r],"plus")
        torch.manual_seed(19)
        x=torch.randn(r.n,32)
        def dense(x):
            a,b=dense_inputs(d,len(x))
            for _ in range(2):
                z=((a@x)*net.gain[d["gk"]]+net.offset[d["gk"]]).tanh()
                x=x+.5*(b@z)
            return x
        def gather(x):
            for _ in range(2):x=net.propagate(x,d)
            return x
        err=(dense(x)-gather(x)).abs().max().item();assert err<2e-5
        t1=[];t2=[]
        for _ in range(51):
            t=time.perf_counter_ns();dense(x);t_=time.perf_counter_ns();gather(x);t_end=time.perf_counter_ns()
            t1.append((t_-t)/1000);t2.append((t_end-t_)/1000)
        out["fixtures"][tag]=dict(**scope_size(r),dense_incidence_bytes=8*r.n*len(r.graph[2]),
             dense_vs_scatter_max_error=err,dense_build_and_two_rounds_us=percent(t1[1:]),scatter_two_rounds_us=percent(t2[1:]))
    for tag,port in [("synergy","event/after_exhaust"),("deck_synergy","potential/event/after_exhaust")]:
        r=rs[tag];d=collate([r],"plus")
        before=net(d)
        key=db["kinds"].index(port)
        d["gr"]=d["gr"][d["gk"][d["gr"][:,1]]//2!=key]
        d["receiver_norm"]=torch.bincount(d["gr"][:,0],minlength=r.n).clamp_min(1).float().sqrt()[:,None]
        after=net(d)
        card=next(i for i,e in enumerate(r.entities) if e[1]=="BurningPact")
        opts=np.flatnonzero((r.act[:,0]==card)|(r.act[:,1]==card))
        assert len(opts)
        delta=float((before[0][opts]-after[0][opts]).abs().max())
        assert delta>1e-6
        out["event_cut"][tag]=dict(card_bound_rows=len(opts),max_action_logit_delta=delta,menu_unchanged=True)
    # Dense per-sample matrices never include off-diagonal cross-sample pairs.
    # Measure their construction too; packed batches are already the input contract.
    measurements=[]
    for j in range(0,128,16):
        rows=[rs[f"frozen/{i}"] for i in range(j,j+16)]
        d=collate(rows,"plus");n=sum(r.n for r in rows);x=torch.randn(n,32)
        for rep in range(4):
            t=time.perf_counter_ns();pieces=[]
            for start,r in zip(np.cumsum([0]+[q.n for q in rows[:-1]]),rows):
                gs,gr,k=r.graph
                ns=len(k);a=torch.zeros((ns,r.n));b=torch.zeros((r.n,ns))
                s,h,c=torch.from_numpy(gs).T;e,h2=torch.from_numpy(gr).T
                a.index_put_((h,s),c.float(),accumulate=True);b.index_put_((e,h2),torch.ones_like(e,dtype=torch.float32),accumulate=True)
                a/=a.sum(1).clamp_min(1)[:,None];b/=b.sum(1).clamp_min(1).sqrt()[:,None]
                z=x[start:start+r.n];k=torch.from_numpy(k)
                for _ in range(2):z=z+.5*b@((a@z)*net.gain[k]+net.offset[k]).tanh()
                pieces.append(z)
            t1=time.perf_counter_ns();y=net.propagate(net.propagate(x,d),d);t2=time.perf_counter_ns()
            torch.testing.assert_close(y,torch.cat(pieces),atol=5e-6,rtol=1e-5)
            if rep:measurements.append([(t1-t)/1000,(t2-t1)/1000])
    out["batch16_two_rounds_us"]={k:percent(v) for k,v in zip(("dense_per_sample","packed_scatter"),zip(*measurements))}
    out["torch_fixture_process_peak_bytes"]=peak();save(EXP/"diagnostics.json",out)
if __name__=="__main__":main()
