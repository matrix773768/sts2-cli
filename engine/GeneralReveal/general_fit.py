"""Fit matched R0/R1 on mixed absolute and two independently normalized pair losses."""
from collections import Counter,defaultdict
from hashlib import sha256
from time import perf_counter,time

import numpy as np
import torch

from general_paths import FORMAT,OUT,PREVIOUS,RAW,ROOMS,WEIGHTS,cutoff,open_pin,pin,read,save,sha
from general_cache import arrays,collect,get_tensors
from general_metrics import measure
from general_model import R0,R1,make_model
from pipeline import digest

ARMS=("R0","R1")
MARKS=(0,512,1024,2048,4096,8192)
SEED=1312026
LR=.0006
SAMPLING={"natural":(4,8,8),"paired":(12,24,24)}


class Sampler:
    def __init__(self,records):
        self.classes=defaultdict(lambda:defaultdict(list))
        self.population=Counter()
        self.records=records
        for i,x in enumerate(records):
            key=x["kind"],x["root"]["room"]
            self.classes[key][x["root"]["seed"]].append(i)
            self.population[(key,self.category(x))]+=1
        self.index={}
        for key,groups in self.classes.items():
            entries=[]
            for world,indices in sorted(groups.items()):
                w=np.array([1./np.sqrt(self.population[key,self.category(records[i])]) for i in indices])
                entries.append((np.array(indices,dtype=np.int32),np.cumsum(w/w.sum())))
            self.index[key]=entries

    @staticmethod
    def category(x):
        f=x["detail"]["F"]
        return (x["root"]["category"],f["kind"],f["event"],bool(x["coverage"]["multiple_immediate"]))

    def draw(self,gen):
        batch=[]
        for mode,counts in SAMPLING.items():
            for room,n in zip(ROOMS,counts,strict=True):
                options=self.index[mode,room]
                for i,u in zip(gen.integers(len(options),size=n),gen.random(n),strict=True):
                    indices,bound=options[i]
                    batch.append(indices[min(len(indices)-1,np.searchsorted(bound,u))])
        return np.asarray(batch,dtype=np.int32)


def terms(net,resources,batch,ix):
    idx,valid,hp,target,c_err,det=(x[ix] for x in batch)
    n=idx.shape[1]
    loss=net(*get_tensors(resources,idx.flatten())).reshape_as(hp)
    err=(hp-target)/8-loss
    a=((err.square()*valid).sum(1)/valid.sum(1)).mean()
    within=valid[:,:,None]&valid[:,None,:]&torch.ones(n,n,dtype=torch.bool,device=err.device).triu(1)
    w=((err[:,:,None]-err[:,None,:]).square()*within).sum((1,2))
    nrr=within.sum((1,2))
    rr=(w/nrr.clamp_min(1)).sum()/(nrr>0).sum().clamp_min(1)
    across=valid[:,:,None]&det[:,None,:]
    w=((err[:,:,None]-c_err[:,None,:]).square()*across).sum((1,2))
    nrd=across.sum((1,2))
    rd=(w/nrd.clamp_min(1)).sum()/(nrd>0).sum().clamp_min(1)
    return a,rr,rd


def gradient(net,material,batch,ix):
    items=terms(net,material,batch,ix)
    pars=list(net.named_parameters())
    stats={}
    for title,loss in zip(("absolute","RR","RD"),items,strict=True):
        grad=torch.autograd.grad(loss,[p for _,p in pars],retain_graph=True,allow_unused=True)
        groups=defaultdict(list)
        for (name,_),g in zip(pars,grad,strict=True):
            if g is not None:groups["base" if name.startswith("base") else "resource"].append(g.square().sum())
        stats[title]={k:float(torch.stack(v).sum().sqrt()) for k,v in groups.items()}
    return stats


@torch.inference_mode()
def predict(net,resources,records):
    dev=resources["common"].device
    predictions=[]
    for row in records:
        actions=list(row["actions"])
        indices=torch.tensor([row["actions"][a] for a in actions],dtype=torch.long,device=dev)
        loss=net(*get_tensors(resources,indices)).cpu().tolist()
        predictions.append({a:row["detail"][a]["source_hp"]-x*8 for a,x in zip(actions,loss,strict=True)})
    return predictions


def checkpoint(name,step,net,opt,sampler,stream,cache):
    folder=WEIGHTS/name
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/f"{step:05}.pt"
    tmp=path.with_suffix(".writing")
    torch.save(dict(model={k:v.detach().cpu() for k,v in net.state_dict().items()},
                    optimizer=opt.state_dict(),step=step,sampler=sampler.bit_generator.state,
                    cpu_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state() if torch.cuda.is_available() else None,
                    id=name,format=FORMAT,teacher=cache["frozen"],dataset=cache["production"],encoding=cache["encoding"],
                    batch_digest=stream.hexdigest(),sampling=SAMPLING),tmp)
    tmp.replace(path)
    return pin(path)


def run():
    assert read(OUT/"gate-final.json")["partial_shuffle_hook_mask"]
    cache=collect()
    train,dev=cache["records"]["train"],cache["records"]["dev"]
    assert len(train)>=2000 and len(dev)>=320,"insufficient isolated roots"
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.use_deterministic_algorithms(True)
    gpu=torch.cuda.is_available()
    device="cuda" if gpu else "cpu"
    dev_data={k:cache[k] for k in ("common","resource","mapstate","weights","meta")}
    train_data,batch=arrays(cache,train,device)
    torch.manual_seed(SEED)
    first=R0()
    second=R1()
    second.base.load_state_dict(first.base.state_dict())
    heads={"R0":first.to(device),"R1":second.to(device)}
    opt={k:torch.optim.AdamW(v.parameters(),lr=LR,weight_decay=.01,foreach=False,fused=False) for k,v in heads.items()}
    sampler=Sampler(train)
    rng=np.random.default_rng(SEED)
    stream=sha256()
    history={}
    summaries={}
    raw_indices=[]
    losses={k:[] for k in ARMS}
    timings={}
    restored={}
    last=perf_counter()
    t=perf_counter()
    for step in range(MARKS[-1]+1):
        if step in MARKS:
            probe_gen=np.random.default_rng()
            probe_gen.bit_generator.state=rng.bit_generator.state
            probe=torch.as_tensor(sampler.draw(probe_gen),device=device,dtype=torch.long)
            point={}
            for name,model in heads.items():
                saved=checkpoint(name,step,model,opt[name],rng,stream,cache)
                proof=torch.load(open_pin(saved),map_location="cpu",weights_only=False)
                cpu=make_model(name)
                cpu.load_state_dict(proof["model"])
                predicted=predict(cpu,dev_data,dev)
                sample=predict(model,train_data,dev[:24])
                delta=max(abs(predicted[i][a]-q) for i,x in enumerate(sample) for a,q in x.items())
                assert delta<=.00025,(name,step,delta)
                point[name]=dict(weight=saved,prediction=predicted,device_max_abs_HP=delta,
                    gradients=gradient(model,train_data,batch,probe),main=measure(dev,predicted,"primary"))
            summaries[str(step)]=point
            save(OUT/"fit-primary.json",dict(points=summaries,curve=history,seconds=perf_counter()-t,
                 device=device,fit_intervals=timings,restore=restored,batches=stream.hexdigest()))
            print(step,{k:{w:round(s["main"]["errors"]["all"][w]["rmse"],3)
                     for w in ("abs","rr","rd")} for k,s in point.items()},flush=True)
            if time()+150>=cutoff() or step==MARKS[-1]:break
            last=perf_counter()
        idx=sampler.draw(rng)
        raw_indices.append(idx)
        stream.update(idx.tobytes())
        ix=torch.as_tensor(idx,device=device,dtype=torch.long)
        for name,model in heads.items():
            optimizer=opt[name]
            optimizer.zero_grad(set_to_none=True)
            l=terms(model,train_data,batch,ix)
            sum(l).backward()
            optimizer.step()
            losses[name].append(torch.stack([z.detach() for z in l]))
            if step==2048:
                state=torch.load(open_pin(summaries[str(step)][name]["weight"]),map_location=device,weights_only=False)
                replica=make_model(name).to(device)
                replica.load_state_dict(state["model"])
                op=torch.optim.AdamW(replica.parameters(),lr=LR,weight_decay=.01,foreach=False,fused=False)
                op.load_state_dict(state["optimizer"])
                next_sampler=np.random.default_rng()
                next_sampler.bit_generator.state=state["sampler"]
                assert np.array_equal(idx,sampler.draw(next_sampler))
                t2=terms(replica,train_data,batch,ix)
                assert all(torch.equal(a,b) for a,b in zip(l,t2,strict=True))
                op.zero_grad(set_to_none=True)
                sum(t2).backward()
                op.step()
                assert all(torch.equal(v,replica.state_dict()[k]) for k,v in model.state_dict().items())
                restored[name]=dict(step=2048,next=digest(idx.tolist()),verified=True)
        if (step+1)%128==0:
            key=str(step+1)
            history[key]={k:torch.stack(v).mean(0).cpu().tolist() for k,v in losses.items()}
            times=perf_counter()
            timings[key]=times-last
            last=times
            losses={k:[] for k in ARMS}
    trace=RAW/"actual-batches.npz"
    tmp=trace.with_name("batches.writing.npz")
    seq=np.stack(raw_indices)
    np.savez_compressed(tmp,indices=seq)
    tmp.replace(trace)
    exposures=Counter()
    for i in seq.ravel():
        item=train[int(i)]
        exposures.update({item["kind"]:1,item["root"]["room"]:1,"class/"+item["root"]["category"]:1,
                          "F/"+item["detail"]["F"]["kind"]+"/"+str(item["detail"]["F"]["event"] or "none"):1})
    weights=read(PREVIOUS/"fit-primary.json")["points"]["2048"]["R-B"]["weight"]
    baseline=R0()
    baseline.base.load_state_dict(torch.load(open_pin(weights),map_location="cpu",weights_only=False)["model"])
    history_scores=predict(baseline,dev_data,dev)
    history_main=measure(dev,history_scores,"primary")
    accepted=[]
    for s,group in summaries.items():
        if s=="0":continue
        for a,q in group.items():
            for threshold in (0,1,2):
                row=q["main"]["policies"].get(f"gate/{threshold}",{})
                if row.get("change",0)>=5 and row.get("gain",0)>0 and row["rescue"]>=row["added"]:
                    accepted.append((row["gain"],-q["main"]["errors"]["all"]["rd"]["rmse"],-int(s),threshold,a))
    choose=None
    if accepted:
        _,_,s,th,a=max(accepted)
        choose=dict(arm=a,step=-s,threshold=th,weight=summaries[str(-s)][a]["weight"])
    save(OUT/"selection.json",dict(chosen=choose,trace=pin(trace),primary=sha(OUT/"fit-primary.json")))
    independent={s:{a:measure(dev,q["prediction"],"holdout") for a,q in pnt.items()} for s,pnt in summaries.items()}
    historical=dict(weight=weights,primary=history_main,holdout=measure(dev,history_scores,"holdout"))
    test=None
    good=False
    if choose:
        test=independent[str(choose["step"])][choose["arm"]]["policies"][f"gate/{choose['threshold']}"]
        good=(test["change"]>=5 and test["gain"]>0 and test["ci"] is not None and
              test["ci"][0]>=0 and test["rescue"]>=test["added"])
    # Both new arms receive a native comparison. Diagnostic representatives
    # choose by primary gate performance and use zero intervention unless admitted.
    compare={}
    for name in ARMS:
        candidates=[]
        for s,b in summaries.items():
            if int(s)==0:continue
            primary=b[name]["main"]
            top=primary["policies"].get("gate/0",{}).get("gain",0)
            candidates.append((top,-primary["errors"]["all"]["rd"]["rmse"],-int(s)))
        best=max(candidates)
        step=-best[2]
        compare[name]=dict(arm=name,step=step,threshold=0,weight=summaries[str(step)][name]["weight"],admit=False)
    if good:compare[choose["arm"]]=dict(choose,admit=True)
    save(OUT/"offline.json",dict(chosen=choose,gate=test,admitted=good,compare=compare,independent=independent,
         R0_old=historical,steps=int(max(summaries,key=int)),samples=int(seq.size),root_exposures=dict(exposures),
         distinct_train_indices=len(set(seq.ravel())),trace=pin(trace),fit_intervals=timings,device=device,
         parameter_count={k:sum(p.numel() for p in v.parameters()) for k,v in heads.items()},restore=restored,
         seconds=perf_counter()-t,cache_seconds=cache["cache_time"]))
    print("end",good,choose,device,round(perf_counter()-t,1),flush=True)


if __name__=="__main__":run()
