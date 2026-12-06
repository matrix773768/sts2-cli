"""Train matched F-Joint and R2 at the frozen budget and governance gates."""
from hashlib import sha256
from statistics import mean
from time import perf_counter,time

import numpy as np
import torch

from joint_paths import ARMS,OUT,RAW,SCHEMA,WEIGHTS,cutoff,open_pin,pin,read,save,sha
from joint_cache import read_cache
from joint_metrics import metrics,predict
from joint_model import initial,restoration
from joint_objectives import QUOTAS,TERMS,Sampler,flatten_natural,gradient_report,objective,prepared,split_optim
from pipeline import digest
from search_census import rank

MARKS=(0,128,256,512,1024,2048,4096)
SEED=1332026


def checkpoint(arm,step,model,optimizer,generator,stream,source,initial_state):
    path=WEIGHTS/arm/f"{step:05}.pt"
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(".writing")
    torch.save(dict(format=SCHEMA,arm=arm,step=step,features=source,init=initial_state,
                    model={k:v.detach().cpu() for k,v in model.state_dict().items()},
                    optimizer=optimizer.state_dict(),sampler=generator.bit_generator.state,
                    cpu_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state() if torch.cuda.is_available() else None,
                    order=stream.hexdigest(),quotas=QUOTAS),temp)
    temp.replace(path)
    return pin(path)


def fixed_rows(training,natural):
    answer=[]
    for kind,limit,source in (
        ("paired",192,training),("natural",96,training),("natural_C",96,natural)):
        for room in ("Ordinary","Elite","Boss"):
            rows=[r for r in source if r["kind"]==kind and r["root"]["room"]==room]
            rows.sort(key=lambda x:rank("search3-fixed-"+kind,x["root"]["id"],*x["c_actions"]))
            answer.extend(rows[:limit//3])
    return answer


def update(model,optimizer,data,c,r):
    optimizer.zero_grad(set_to_none=True)
    losses=objective(model,data,c,r)
    sum(losses).backward()
    optimizer.step()
    return torch.stack([x.detach() for x in losses])


def params_delta(model,original):
    changes={}
    for k,v in model.state_dict().items():
        name="C" if k.startswith("c.head") else k.split(".")[1] if k.startswith("c.") else "R"
        diff=v.detach().cpu()-original[k]
        row=changes.setdefault(name,dict(square=0.,max_abs=0.,changed=0,elements=0))
        row["square"]+=float(diff.square().sum())
        row["max_abs"]=max(row["max_abs"],float(diff.abs().max()))
        row["changed"]+=int(diff.count_nonzero())
        row["elements"]+=diff.numel()
    for item in changes.values():
        item["l2"]=item.pop("square")**.5
    return changes


def train():
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.use_deterministic_algorithms(True)
    assert read(OUT/"gate.json")["passed"]
    frozen,feature=read_cache()
    cpu=frozen["tensors"]
    device="cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(SEED)
    native=flatten_natural(frozen["natural"])
    train_rows=frozen["records"]["train"]+native
    dev=frozen["records"]["dev"]
    diagnostic=fixed_rows(frozen["records"]["train"],native)
    data={k:(v.to(device) if isinstance(v,torch.Tensor) else v) for k,v in cpu.items()}
    c,r=(q.to(device) for q in prepared(train_rows))
    sampler=Sampler(train_rows)
    models={}
    for arm in ARMS:
        m,origin=initial()
        m.freeze_shared(arm=="F-Joint")
        models[arm]=m.to(device)
    original={k:v.detach().cpu().clone() for k,v in models["F-Joint"].state_dict().items()}
    assert all(torch.equal(x,models["R2"].state_dict()[k].cpu()) for k,x in original.items())
    optim={a:split_optim(v) for a,v in models.items()}
    stream=sha256()
    rng=np.random.default_rng(SEED)
    curve={}
    points={}
    sequences=[]
    losses={k:[] for k in ARMS}
    times={}
    last=perf_counter()
    started=last
    recovered={}
    for step in range(MARKS[-1]+1):
        if step in MARKS:
            row={}
            probe_gen=np.random.default_rng()
            probe_gen.bit_generator.state=rng.bit_generator.state
            idx=torch.as_tensor(sampler.draw(probe_gen),device=device,dtype=torch.long)
            for arm,m in models.items():
                checked=checkpoint(arm,step,m,optim[arm],rng,stream,feature["raw"],origin)
                first=restoration(checked)
                d=predict(first,cpu,dev)
                fit=predict(first,cpu,diagnostic)
                accelerator=predict(m,data,dev[:48])
                errors=[abs(a[b][k]-d[i][b][k]) for i,a in enumerate(accelerator) for b in ("c","r") for k in a[b]]
                agreement=max(errors,default=0)
                assert agreement<=.0005,(arm,step,agreement)
                delta=params_delta(m,original)
                if arm=="F-Joint":
                    assert all(delta[k]["changed"]==0 for k in ("ids","encode","player","enemy","read"))
                row[arm]=dict(weight=checked,primary=metrics(dev,d,"primary"),fit=metrics(diagnostic,fit,"primary"),
                              gradients=gradient_report(m,data,c.subset(idx),r.subset(idx)),diff=delta,
                              cpu_gpu_delta_HP=agreement)
            points[str(step)]=row
            save(OUT/"fit-progress.json",dict(points=points,curve=curve,times=times,device=device,
                    seconds=perf_counter()-started,restore=recovered,digest=stream.hexdigest()))
            print("joint",step,{k:[round(v["primary"]["c_abs"]["all"]["rmse"],3),
                  round(v["primary"]["r_and_cr"]["errors"]["all"]["rr"]["rmse"],3)] for k,v in row.items()},flush=True)
            if step==MARKS[-1] or time()+160>=cutoff("fit_stop"):break
            last=perf_counter()
        seq=sampler.draw(rng)
        sequences.append(seq)
        stream.update(seq.tobytes())
        ix=torch.as_tensor(seq,dtype=torch.long,device=device)
        cs,rs=c.subset(ix),r.subset(ix)
        for arm,m in models.items():
            l=update(m,optim[arm],data,cs,rs)
            losses[arm].append(l)
            if step==128:
                ref=points[str(step)][arm]["weight"]
                state=torch.load(open_pin(ref),map_location=device,weights_only=False)
                copy=restoration(ref).to(device)
                copy.freeze_shared(arm=="F-Joint")
                op=split_optim(copy)
                op.load_state_dict(state["optimizer"])
                gen=np.random.default_rng()
                gen.bit_generator.state=state["sampler"]
                assert np.array_equal(seq,sampler.draw(gen))
                assert torch.equal(l,update(copy,op,data,cs,rs))
                assert all(torch.equal(v,copy.state_dict()[k]) for k,v in m.state_dict().items())
                recovered[arm]=dict(step=step,matched=True,next=digest(seq.tolist()))
        if (step+1)%64==0:
            key=str(step+1)
            curve[key]={k:dict(zip(TERMS,torch.stack(v).mean(0).cpu().tolist(),strict=True)) for k,v in losses.items()}
            times[key]=perf_counter()-last
            last=perf_counter()
            losses={k:[] for k in ARMS}
    batch=np.stack(sequences)
    path=RAW/"matched-batches.npz"
    tmp=path.with_name("batches.writing.npz")
    np.savez_compressed(tmp,indices=batch)
    tmp.replace(path)
    idx=RAW/"train-index.json"
    save(idx,[dict(id=r["root"]["id"],C=list(r["c_actions"]),R=list(r["actions"]),world=r["root"]["seed"],
                   kind=r["kind"],room=r["root"]["room"]) for r in train_rows])
    eligible=[int(k) for k in points if int(k)>0]
    def select(s):
        balanced=[]
        for arm,item in points[str(s)].items():
            a=item["primary"]
            balanced.append(a["c_abs"]["all"]["rmse"]+a["cc"]["all"]["rmse"]+
                            a["r_and_cr"]["errors"]["all"]["rd"]["rmse"])
        return mean(balanced),s
    selected=min(eligible,key=select)
    save(OUT/"fit.json",dict(points={k:{a:v["weight"] for a,v in x.items()} for k,x in points.items()},steps=len(batch),
          chosen=selected,score={str(s):select(s)[0] for s in eligible},trace=pin(path),train_index=pin(idx),
          fit_scope=[dict(id=r["root"]["id"],paths=list(r["c_actions"])) for r in diagnostic],
          matched_trace=stream.hexdigest(),samples=int(batch.size),distinct_train_indices=len(set(batch.ravel())),
          device=device,seconds=perf_counter()-started,initial=origin,restoration=recovered,
          peak_MiB=torch.cuda.max_memory_allocated()/2**20 if device=="cuda" else None))
    print("fit complete",len(batch),"common step",selected,"seconds",perf_counter()-started,flush=True)


if __name__=="__main__":train()
