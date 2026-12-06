"""Matched R head training with frozen features and an independent threshold holdout."""
from collections import Counter, defaultdict
from time import perf_counter,time
import numpy as np
import torch
from shared_paths import FORMAT, OUT, RAW, ROOMS, WEIGHTS, cutoff, open_pin, pin, read, save, sha
from shared_runtime import Runtime,p
from shared_model import Encoder,FEATURE_DIM,architecture
from analysis_search import cluster_interval
from pipeline import digest

MARKS=(0,512,1024,2048,4096)
THRESHOLDS=(0.,1.,2.)
LR=.0006
SEED=1312026
ARMS=("R-A","R-B")


def measure(v):
    v=np.asarray(v,dtype=float)
    return dict(n=len(v),bias=float(v.mean()),mae=float(abs(v).mean()),rmse=float(np.sqrt((v*v).mean()))) if len(v) else dict(n=0)


def compile_groups():
    index=OUT/"production-main.json"
    inputs=read(index)
    cache=RAW/"features.pt"
    if cache.exists():
        old=torch.load(cache,map_location="cpu",weights_only=False)
        assert old["source"]==sha(index)
        return old
    runtime=Runtime()
    shared=p.value()
    shared.model.load_state_dict(runtime.model)
    frozen_id=runtime.identity["weight"]
    runtime.close()
    enc=Encoder(shared.model)
    tic=perf_counter()
    by={"train":[],"dev":[]}
    identifiers={"train":set(),"dev":set()}
    coverage=defaultdict(Counter)
    raw_index=[]
    for ref in inputs["files"]:
        if not ref["selected"]: continue
        data=read(open_pin(ref["asset"]))
        split=data["split"]
        recipe=read(open_pin(data["recipe"]))
        routes=recipe["routes"]
        labels={}
        used=set()
        for phase, outcomes in data["labels"].items():
            slate,draws=defaultdict(list),defaultdict(set)
            for a in outcomes:
                draws[a["i"]].add(a["sample"])
                slate[a["candidate"]].append(a)
            assert set(draws)==set(range(8)) and all(len(s)==1 for s in draws.values())
            keys={v for vals in draws.values() for v in vals}
            assert len(keys)==8 and not used & keys
            used.update(keys)
            labels[phase]={k:sorted(v,key=lambda a:a["i"]) for k,v in slate.items()
                           if len(v)==8 and all(a["verified"] for a in v)}
        d_routes=[r for r in routes if r["family"]=="D96"]
        r_routes=[r for r in routes if "context" in r and all(r["id"] in t for t in labels.values())]
        assert r_routes[0]["id"]=="F" and d_routes[0]["category"]=="best"
        identifiers[split].add(data["seed"])
        coverage[split].update({data["room"]:1})
        coverage[split].update(r=len(r_routes),d=len(d_routes),routes=ref["routes"],verified=ref["verified"])
        coverage[split]["F/"+r_routes[0]["kind"]+"/"+(r_routes[0]["event"] or "no_immediate_barrier")]+=1
        for r in r_routes[1:]: coverage[split][r["id"]]+=1
        starts,feats=defaultdict(list),{}
        for i,r in enumerate(r_routes):
            starts[digest(r["context"])].append((i,r))
        for same in starts.values():
            rows=enc.features(same[0][1]["context"],recipe["entry"]["deck"],[r["action"] for _,r in same])
            for (i,_),row in zip(same,rows,strict=True): feats[i]=row
        routes_r=[r["id"] for r in r_routes]
        routes_d=[r["id"] for r in d_routes]
        bundle=dict(id=data["root"], seed=data["seed"], room=data["room"], enc=data["enc"],
                    feature=torch.stack([feats[i] for i in range(len(feats))]),
                    r_hp=[r["context"]["board"]["hp"] for r in r_routes],
                    gate_type=r_routes[0]["kind"], gate_event=r_routes[0]["event"],gate_card=r_routes[0]["card"],
                    d_scores=[r["score"] for r in d_routes],r_kind=routes_r,
                    routes={s:{k:[a["fight"]["hp"] for a in v[k]] for k in routes_r+routes_d} for s,v in labels.items()},
                    wins={s:{k:[a["fight"]["win"] for a in v[k]] for k in routes_r+routes_d} for s,v in labels.items()},
                    f="F", d=routes_d[0])
        bundle["r_mean"]=[float(np.mean(bundle["routes"]["primary"][key])) for key in routes_r]
        bundle["d_mean"]=[float(np.mean(bundle["routes"]["primary"][key])) for key in routes_d]
        by[split].append(bundle)
        raw_index.append(dict(id=data["root"],seed=data["seed"],room=data["room"],split=split,
                              record=ref["asset"],recipe=data["recipe"]))
    assert not identifiers["train"] & identifiers["dev"]
    obj=dict(source=sha(index),frozen=frozen_id,format=FORMAT,groups=by,worlds={k:len(v) for k,v in identifiers.items()},
             counts=coverage,cache_wall=perf_counter()-tic,encoding_clock=dict(enc.clock))
    cache.parent.mkdir(parents=True,exist_ok=True)
    tmp=cache.with_suffix(".writing")
    torch.save(obj,tmp);tmp.replace(cache)
    save(OUT/"feature-index.json",dict(source=obj["source"],asset=pin(cache),frozen=frozen_id,
        groups=raw_index,counts=coverage,worlds=obj["worlds"],cache_wall=obj["cache_wall"],
        encoding_clock=obj["encoding_clock"]))
    print("feature cache",{k:len(v) for k,v in by.items()},obj["cache_wall"],flush=True)
    return obj


def make_arrays(rows):
    count=len(rows)
    max_r=max(len(r["feature"]) for r in rows)
    x=torch.zeros(count,max_r,FEATURE_DIM)
    valid=torch.zeros(count,max_r,dtype=torch.bool)
    hp=torch.zeros(count,max_r)
    target=torch.zeros(count,max_r)
    c_error=torch.zeros(count,3)
    c_mask=torch.zeros(count,3,dtype=torch.bool)
    for i,r in enumerate(rows):
        n,d=len(r["r_hp"]),len(r["d_scores"])
        x[i,:n]=r["feature"]
        valid[i,:n]=True
        hp[i,:n]=torch.tensor(r["r_hp"])
        target[i,:n]=torch.tensor(r["r_mean"])
        c_error[i,:d]=torch.tensor(r["d_scores"])-torch.tensor(r["d_mean"])
        c_mask[i,:d]=True
    return x,valid,hp,target,c_error,c_mask


def update(head,optimizer,data,indices,use_relative):
    x,valid,hp,target,c_error,c_mask=(z[indices] for z in data)
    error=(hp-target)/8-head(x).squeeze(-1)
    absolute=((error.square()*valid).sum(-1)/valid.sum(-1)).mean()
    pair_mask=valid[:,:,None]&c_mask[:,None,:]
    pair=(error[:,:,None]-c_error[:,None,:]/8).square()
    relative=((pair*pair_mask).sum((1,2))/pair_mask.sum((1,2))).mean()
    optimizer.zero_grad(set_to_none=True)
    (absolute+use_relative*relative).backward()
    optimizer.step()
    return float(absolute.detach()),float(relative.detach())


@torch.inference_mode()
def prediction(head, rows):
    return [[float(hp-head(f[None])[0,0]*8) for f,hp in zip(r["feature"],r["r_hp"],strict=True)] for r in rows]


def dev_metrics(dev, values, fold):
    groups=defaultdict(list)
    effects={str(int(t)):[] for t in THRESHOLDS}
    for root, guesses in zip(dev,values,strict=True):
        f,d=root["f"],root["d"]
        truth,wins=root["routes"][fold],root["wins"][fold]
        delta=np.asarray(truth[d],dtype=float)-np.asarray(truth[f],dtype=float)
        gd=root["d_scores"][0]-guesses[0]
        primary=np.asarray(root["routes"]["primary"][d])-np.asarray(root["routes"]["primary"][f])
        tags=["all",root["room"],root["gate_type"]+"/"+(root["gate_event"] or "no_immediate_barrier")]
        if abs(primary.mean())<=2: tags+=["near_2HP"]
        if primary.std(ddof=1)>=6: tags+=["high_noise"]
        r_error=[guess-float(np.mean(truth[k])) for k,guess in zip(root["r_kind"],guesses,strict=True)]
        for t in tags:
            groups[t].append(dict(r=r_error,r_f=r_error[0],gap=gd-delta.mean(),pred=gd,
                                  true=delta.mean(),sd=float(delta.std(ddof=1))))
        truth_gain=float(delta.mean())
        rescue=int(np.sum(np.logical_and(np.logical_not(wins[f]),wins[d])))
        added=int(np.sum(np.logical_and(wins[f],np.logical_not(wins[d]))))
        for t in THRESHOLDS:
            change=gd>t
            effects[str(int(t))].append(dict(seed=root["seed"],room=root["room"],
                    gain=truth_gain if change else 0.,change=bool(change),
                    rescue=rescue if change else 0,added=added if change else 0,
                    id=root["id"],gap=gd,actual=truth_gain))
    summarized={}
    for label,rs in groups.items():
        paired=[a for a in rs if a["true"]]
        summarized[label]=dict(absolute=measure([v for a in rs for v in a["r"]]),f=measure([v["r_f"] for v in rs]),
                               gap=measure([v["gap"] for v in rs]),mean_paired_sd=float(np.mean([v["sd"] for v in rs])),
                               directional=float(np.mean([(a["pred"]>0)==(a["true"]>0) for a in paired])) if paired else None)
    policy={}
    for limit,rows in effects.items():
        gain,ci=cluster_interval(rows)
        policy[limit]=dict(n=len(rows),gain=gain,ci=ci,changed=sum(x["change"] for x in rows),
                           rescue=sum(x["rescue"] for x in rows),added=sum(x["added"] for x in rows),per_root=rows)
    return dict(groups=summarized,policy=policy)


def checkpoint(folder,head,optim,step,gen,data,fit_wall):
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/f"{step:04}.pt"
    tmp=dest.with_suffix(".writing")
    torch.save(dict(model=head.state_dict(),optimizer=optim.state_dict(),updates=step,
                    sampler=gen.bit_generator.state,torch_rng=torch.get_rng_state(),
                    schema=FORMAT,frozen=data["frozen"],source=data["source"],fit_wall=fit_wall),tmp)
    tmp.replace(dest)
    return pin(dest)


def run():
    data=compile_groups()
    train,dev=[data["groups"][k] for k in ("train","dev")]
    assert len(train)>=64 and len(dev)>=48
    torch.set_num_threads(1)
    torch.manual_seed(SEED)
    first,second=architecture(),architecture()
    second.load_state_dict(first.state_dict())
    heads=dict(zip(ARMS,[first,second],strict=True))
    optim={k:torch.optim.AdamW(v.parameters(),lr=LR,weight_decay=.01) for k,v in heads.items()}
    gen=np.random.default_rng(SEED)
    arrays=make_arrays(train)
    room_index=[[i for i,x in enumerate(train) if x["room"]==room] for room in ROOMS]
    history,marks,points={},{},{}
    t=perf_counter()
    stream=[]
    restored={}
    for step in range(MARKS[-1]+1):
        if step in MARKS:
            points[step]={}
            for k,model in heads.items():
                ref=checkpoint(WEIGHTS/k,model,optim[k],step,gen,data,perf_counter()-t)
                scores=prediction(model,dev)
                check=torch.load(open_pin(ref),map_location="cpu",weights_only=False)
                copy=architecture();copy.load_state_dict(check["model"])
                assert scores==prediction(copy,dev)
                primary=dev_metrics(dev,scores,"primary")
                points[step][k]=dict(weight=ref,primary=primary,prediction=scores)
            save(OUT/"fit-primary.json",dict(curve={str(k):v for k,v in history.items()},
                 points={str(k):v for k,v in points.items()},cache=data["source"],batch_digest=digest(stream),wall=perf_counter()-t))
            print("fit",step,[(k,round(v["primary"]["groups"]["all"]["gap"]["rmse"],4)) for k,v in points[step].items()],flush=True)
            if time()+100>=cutoff(): break
        if step==MARKS[-1]: break
        ix=np.concatenate([gen.choice(room,size=40,replace=True) for room in room_index])
        stream.append(ix.tolist())
        for arm,model in heads.items():
            loss=update(model,optim[arm],arrays,ix,arm=="R-B")
            marks.setdefault(arm,[]).append(loss)
            if step==2048:
                receipt=points[step][arm]["weight"]
                snap=torch.load(open_pin(receipt),map_location="cpu",weights_only=False)
                a=architecture()
                a.load_state_dict(snap["model"])
                updater=torch.optim.AdamW(a.parameters(),lr=LR,weight_decay=.01)
                updater.load_state_dict(snap["optimizer"])
                next_sampler=np.random.default_rng()
                next_sampler.bit_generator.state=snap["sampler"]
                recovered=np.concatenate([next_sampler.choice(room,size=40,replace=True) for room in room_index])
                assert np.array_equal(ix,recovered)
                assert loss==update(a,updater,arrays,recovered,arm=="R-B")
                assert all(torch.equal(w,a.state_dict()[k]) for k,w in model.state_dict().items())
                restored[arm]=dict(checkpoint=receipt,next_batch=digest(recovered.tolist()),exact=True)
        if (step+1)%128==0:
            history[step+1]={arm:[float(np.mean([x[i] for x in a[-128:]])) for i in range(2)] for arm,a in marks.items()}
    # Freeze one candidate using primary outcomes before evaluating the independent fold.
    items=[]
    for step,scores in points.items():
        if not step: continue
        for arm,z in scores.items():
            for threshold,k in z["primary"]["policy"].items():
                if k["changed"]>=5 and k["gain"]>0 and k["rescue"]>=k["added"]:
                    rmse=z["primary"]["groups"]["all"]["gap"]["rmse"]
                    items.append((k["gain"],-rmse,-step,int(threshold),arm))
    best=None
    if items:
        gain,rmse,minus_step,threshold,arm=max(items)
        best=dict(arm=arm,step=-minus_step,threshold=threshold,primary_gain=gain,gap_rmse=-rmse)
    save(OUT/"offline-selection.json",dict(primary_archive=sha(OUT/"fit-primary.json"),chosen=best))
    independent={step:{k:dev_metrics(dev,z["prediction"],"holdout") for k,z in all_.items()} for step,all_ in points.items()}
    qualify=False
    validated=None
    if best:
        validated=independent[best["step"]][best["arm"]]["policy"][str(best["threshold"])]
        qualify=(validated["changed"]>=5 and validated["gain"]>0 and validated["ci"] is not None and
                 validated["ci"][0]>=0 and validated["rescue"]>=validated["added"])
    shadow=min((z["primary"]["groups"]["all"]["gap"]["rmse"],step,arm)
               for step,g in points.items() if step for arm,z in g.items())
    fallback=dict(step=shadow[1],arm=shadow[2],threshold=0)
    model_id=best if qualify else fallback
    report=dict(selected=best,verified=validated,eligible=qualify,shadow=fallback,
                replay_model=dict(model_id,weight=points[model_id["step"]][model_id["arm"]]["weight"]),
                independent={str(k):v for k,v in independent.items()},wall=perf_counter()-t,
                parameter_count=sum(p.numel() for p in first.parameters()),trained=max(points),learning_rate=LR,
                restore=restored,comparison="source-world-cluster bootstrap, fixed Elite/Boss weights")
    save(OUT/"offline.json",report)
    print("offline selected",best,"eligible",qualify,flush=True)


if __name__=="__main__":
    run()
