"""FP32 curves on real host requests, with frozen decision and threshold comparisons."""
import ast
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import pickle
import subprocess
import sys
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
ASSET=REPO.parent/"sts2-assets"
ROOT=ASSET/"experiment-logs/throughput-0"
BUCKETS=(1,8,32,64,128,256,512)

def read(path):
    return json.loads(path.read_bytes())

def write(name,data):
    path=Path(os.environ["THROUGHPUT_OUTPUT"])/name
    tmp=path.with_suffix(".partial")
    tmp.write_text(json.dumps(data,allow_nan=False,ensure_ascii=False),encoding="utf8")
    tmp.replace(path)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def models(device):
    import torch
    from torch import nn
    policy=read(REPO/"configs/rep-battle-official.json")
    src=REPO/"engine/CombatValue/train.py"
    klass=next(n for n in ast.parse(src.read_text(encoding="utf8")).body
               if isinstance(n,ast.ClassDef) and n.name=="Value")
    ns=dict(torch=torch,nn=nn)
    exec(compile(ast.Module(body=[klass],type_ignores=[]),str(src),"exec"),ns)
    nets={}
    for name,ref,key in (("JB",policy["jb"],"model"),("B40",policy["b40"],"weights")):
        path=ASSET/ref["path"]
        assert sha(path)==ref["sha256"]
        state=torch.load(path,map_location="cpu",weights_only=False)[key]
        net=ns["Value"](state["encode.0.weight"].shape[0])
        net.load_state_dict(state,strict=True)
        nets[name]=net.eval().to(device)
    return nets

def merge(items, np):
    tables=[]; count=offset=0
    indices=np.zeros((sum(len(x[2]) for x in items),max(x[2].shape[1] for x in items)),dtype=np.int32)
    for _,table,idx,*_ in items:
        tables.append(table)
        np.add(idx,offset,out=indices[count:count+len(idx),:idx.shape[1]],where=idx!=0)
        count+=len(idx)
        offset+=len(table)
    return (np.concatenate(tables),indices),max(x[3] for x in items)

def interval(items,np):
    a=np.asarray(items)
    return [float(a.mean()),float(np.quantile(a,.5)),float(np.quantile(a,.95))]

def measure(device,model,prepare,batches,nt=2):
    import numpy as np
    import torch
    cuda=device=="cuda"
    phases={k:[] for k in ("pack","h2d","forward","d2h","end_to_end")}
    process_time=__import__("time").process_time_ns
    cpu=process_time()
    returned=[]
    events=[torch.cuda.Event(enable_timing=True) for _ in range(4)] if cuda else None
    for rep in range(nt):
        for batch in batches:
            t0=perf_counter_ns()
            args,extra=prepare(batch,np)
            host=tuple(torch.from_numpy(x) for x in args)
            t1=perf_counter_ns()
            if cuda:
                a,b,c,d=events
                a.record()
                staged=tuple(x.to(device,non_blocking=True) for x in host)
                b.record()
                y=model(*staged,*extra)
                c.record()
                ans=y.to("cpu",non_blocking=True)
                d.record()
                d.synchronize()
                h2d,forward,d2h=(u.elapsed_time(v)*1e6 for u,v in ((a,b),(b,c),(c,d)))
            else:
                ans=model(*host,*extra)
                h2d,d2h=0,0
                forward=perf_counter_ns()-t1
            end=perf_counter_ns()
            if rep==0:
                returned.append(ans.numpy().copy())
            phases["pack"].append(t1-t0)
            phases["h2d"].append(h2d)
            phases["forward"].append(forward)
            phases["d2h"].append(d2h)
            phases["end_to_end"].append(end-t0)
    return returned,dict(reps=nt,batches=len(batches),actual=[len(b) for b in batches],
                         cpu_s=(process_time()-cpu)/1e9,
                         elapsed={k:sum(v)/1e9 for k,v in phases.items()},
                         latency_ms={k:interval(np.asarray(v)/1e6,np) for k,v in phases.items()})

def ordering(stat,ref,out,original,pred,legal):
    import numpy as np
    err=np.abs(out.astype(np.float64)-ref)
    stat["max_abs"]=max(stat["max_abs"],float(err.max()))
    stat["max_rel"]=max(stat["max_rel"],float((err/np.maximum(np.abs(ref),1e-6)).max()))
    stat["bitwise"]+=int(np.array_equal(out.view(np.uint32),ref.view(np.uint32)))
    a,b=np.asarray(original)[legal],np.asarray(pred)[legal]
    order=np.argsort(-a,kind="stable")
    cand=np.argsort(-b,kind="stable")
    flipped=order[0]!=cand[0]
    stat["top_changed"]+=int(flipped)
    stat["rank_changed"]+=int(not np.array_equal(order,cand))
    if len(a)>1:
        i,j=np.triu_indices(len(a),1)
        aa=a[i]-a[j]
        bb=b[i]-b[j]
        near=np.abs(aa)<=1e-3
        stat["near_pairs"]+=int(near.sum())
        stat["near_changed"]+=int(((np.sign(aa)!=np.sign(bb)) & near).sum())
    return bool(flipped)

def replay_thresholds(traffic, predictions):
    tally=Counter()
    witness={}
    for key,events in traffic.items():
        for event in events:
            if event["kind"] not in ("B","C") or not event["capture"]:
                continue
            receipt=event["receipt"]
            calls=event["calls"]
            if any(x is not None and (key,x) not in predictions for x in calls):
                continue
            step=event["step"]
            kind=event["kind"]
            calls=iter(calls)
            first=next(calls) if kind=="B" else None
            verdict=False
            if kind=="B" and first is None:
                continue
            rows=receipt["samples"]
            values=[]
            for s in rows:
                if "first_c" in s:
                    i=next(calls)
                    values.append(s["quote"] if i is None else predictions[key,i][0][0])
                else:
                    values.append(s.get("quote"))
            assert next(calls,-1)==-1,(key,step,event)
            if kind=="B":
                if receipt["quote"] is None:
                    continue
                scores,legal,_=predictions[key,first]
                best=max(legal,key=scores.__getitem__)
                quote=math.fsum(values)/len(values)
                verdict=scores[best]-quote>1
                tally["B_near"]+=abs(scores[best]-quote-1)<=1e-3
                changed=verdict!=receipt["applied"]
            else:
                stable=receipt["estimates"]
                if "F" not in stable:
                    continue
                new={cid:math.fsum(v for r,v in zip(rows,values) if r["candidate"]==cid)/2 for cid in stable}
                best=max(new,key=new.__getitem__)
                if best!="F" and new[best]-new["F"]<=1:
                    best="F"
                verdict=next(r["path"][0] for r in receipt["candidates"] if r["id"]==best)
                tally["C_near"]+=abs(max((p for k,p in new.items() if k!="F"),default=-1e10)-new["F"]-1)<=1e-3
                changed=verdict!=receipt["chosen"]
            tally[kind]+=1
            if changed:
                tally[kind+"_changed"]+=1
                witness.setdefault(kind,dict(case=key,step=step,calls=event["calls"],receipt=receipt,
                                             new_short=values,new_verdict=verdict))
    return dict(tally),witness

def battle_values(device):
    import numpy as np
    import torch
    sources=[ROOT/"capture2"] + ([ROOT/"focus"] if (ROOT/"focus"/"result.json").is_file() else [])
    traffic={}
    by={k:[] for k in ("JB","B40")}
    inputs={}
    for path in sorted(p for s in sources for p in s.glob("input-*.pkl")):
        ident_file=f"{path.parent.name}/{path.stem}"
        data=pickle.loads(path.read_bytes())
        traffic[ident_file]=data["traffic"]
        for i,row in enumerate(data["samples"]):
            ident=(ident_file,i)
            by[row[0]].append((ident,row))
        inputs[ident_file]=dict(sha256=sha(path),bytes=path.stat().st_size)
    assert all(by.values())
    assert sum(f["bytes"] for f in inputs.values())<1_000_000_000
    nets=models(device)
    curves={}; witnesses={}; thresholds={}
    for k,rows in by.items():
        print("capture",k,len(rows),flush=True)
    for width in BUCKETS:
        updates={}
        for name,data in by.items():
            rows=[r for _,r in data]
            batches=[rows[i:i+width] for i in range(0,len(rows),width)]
            net=nets[name]
            def prepare(batch,np):
                tensors,groups=merge(batch,np)
                return tensors,(groups,)
            for b in batches[:min(3,len(batches))]:
                inputs0,extra=prepare(b,np)
                net(*(torch.from_numpy(x).to(device) for x in inputs0),*extra)
            if device=="cuda":
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
            predictions,times=measure(device,net,prepare,batches)
            stats=Counter()
            offset=0
            for b,y in zip(batches,predictions,strict=True):
                row_pos=0
                for row in b:
                    ident=data[offset][0]
                    _,table,idx,g,ref,_,ends,old_ans,old_vals=row
                    out=y[row_pos:row_pos+len(idx)]
                    candidates=iter(out.tolist())
                    vals=[float(h) if term else float(h)-next(candidates) for h,term in ends]
                    assert next(candidates,None) is None
                    legal=[i for i,(h,term) in enumerate(ends) if not term or h>0] or list(range(len(ends)))
                    assert old_ans==max(legal,key=old_vals.__getitem__)
                    if ordering(stats,ref,out,old_vals,vals,legal):
                        witnesses.setdefault(f"{name}/{width}",dict(input=ident,raw_sha=inputs[ident[0]]["sha256"],
                              reference=ref.tolist(),alternate=out.tolist(),reference_choice=old_ans,
                              alternate_choice=max(legal,key=vals.__getitem__)))
                    updates[ident]=(vals,legal,out)
                    row_pos+=len(idx)
                    offset+=1
            times.update(menus=len(data),rows=sum(len(r[2]) for r in rows),equivalence=dict(stats),
                         peak_cuda=torch.cuda.max_memory_allocated() if device=="cuda" else None)
            curves[f"{name}/{width}"]=times
        thresholds[width],evidence=replay_thresholds(traffic,updates)
        if evidence:
            witnesses["thresholds/"+str(width)]=evidence
        print(device,width,thresholds[width],flush=True)
        write("curves.json",dict(device=device,curves=curves,thresholds=thresholds,
                                witnesses=witnesses,inputs=inputs))

if __name__=="__main__":
    mode=sys.argv[1]
    device=sys.argv[2]
    if device=="cuda" and "--child" not in sys.argv:
        exe=REPO.parent/"rep3e-build/venv/Scripts/python.exe"
        subprocess.run([exe,"-B","-u",__file__,mode,device,"--child"],check=True)
    else:
        import torch
        torch.set_num_threads(1)
        torch.set_float32_matmul_precision("highest")
        torch.backends.cudnn.allow_tf32=False
        torch.backends.cuda.matmul.allow_tf32=False
        with torch.inference_mode():
            if mode=="actor":
                from actor_bench import run
                run(device)
            else:
                battle_values(device)
