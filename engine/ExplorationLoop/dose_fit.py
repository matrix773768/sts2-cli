"""Replay FIX in exact nested dose order with the original CombatValue update."""
from hashlib import sha256
from time import perf_counter,sleep,time

import numpy as np
import torch

from dose_paths import DOSES,LOOP1,OUT,RAW,WEIGHTS,cutoff,open_pin,pin,read,save,sha
from loop1_fit import GROUP_BATCH,NATURAL_BATCH,LR,WEIGHT_DECAY,SEED,diagnose,model_values,paired_tensors,setup,tensorize,update,write_tensor
from pipeline import p


def load_checkpoint(ref):
    return torch.load(open_pin(ref),weights_only=False,map_location="cpu")


def original():
    guard=read(LOOP1/"archive.json")
    assert guard["active"]==0 and guard["result"]["count"]["FIX"]["complete"]==10
    path=LOOP1/"generation-progress.json"
    assert guard["ledgers"][path.name]==sha(path)
    history=read(path)
    points=history["points"]["FIX"]
    base=history["base"]
    parent=base
    worlds=set()
    for q in points:
        production=q["production"]
        assert production["complete"] and production["policy"]["roll"]==32 and production["policy"]["weight"]==base
        tr=q["training"]
        assert tr["learning"]["state_parent"]==parent and tr["verified_conditionals"]==tr["produced_conditionals"]
        parent=tr["learning"]["weight"]
        roster=read(LOOP1/f"gen-{q['gen']:02}-plan.json")
        new={r["seed"] for r in roster["entries"]}
        assert len(new)==646 and new.isdisjoint(worlds)
        worlds.update(new)
    screen=read(LOOP1/"evaluation-plan.json")
    dev={x[0] for entries in screen["screen"].values() for x in entries}
    assert worlds.isdisjoint(dev)
    counts=dict(roots=sum(len(q["training"]["selected"]) for q in points),
                routes=sum(q["training"]["conditionals"] for q in points),
                natural_fights=sum(q["training"]["verified_naturals"] for q in points),
                natural_C=sum(q["training"]["natural_C"] for q in points))
    assert tuple(counts.values())==(5120,39394,6460,30270)
    historical=read(LOOP1/"historical-diagnostic.json")
    save(OUT/"input-contract.json",dict(base=base,counts=counts,worlds=len(worlds),previous=sha(path),
         verified_source=sha(LOOP1/"archive.json"),fixed_panel=sha(LOOP1/"evaluation-plan.json"),historical=historical["features"],
         generations=[dict(gen=q["gen"],features=q["training"]["features"],
                           sampler=q["training"]["learning"]["sampler_trace"],
                           E4=q["training"]["learning"]["weight"],production=q["production"]["files"],
                           selected=q["training"]["selected"]) for q in points]))
    return base,points,load_checkpoint(historical["features"])


def build_order(point, cache, old_parent, device):
    gen=point["gen"]
    tr=point["training"]
    groups=cache["groups"]
    natural=cache["natural"]
    spec=cache["source"]
    assert spec["selected"]==tr["selected"] and spec["production"]==point["production"]["files"]
    assert spec["identity"]==point["production"]["policy"]
    old=read(open_pin(tr["learning"]["sampler_trace"]))
    assert old["groups"]==[q["id"] for q in groups]==tr["selected"]
    assert old["natural"]==[[q["seed"],q["offset"]] for q in natural]
    assert sum(len(x["ids"]) for x in natural)==tr["natural_C"]
    assert all(x["seed"]==int(x["id"].split(":")[0]) for x in groups)
    rng=np.random.default_rng(SEED)
    if old_parent is not None:rng.bit_generator.state=old_parent["sampler"]
    batches=[]
    sides=[]
    epochs=[]
    prefix=[]
    n_prefix=[]
    hashed=sha256()
    for ep in range(64):
        order=rng.permutation(len(groups))
        nat_order=rng.permutation(len(natural))
        cursor=0
        touched=[]
        for ids in np.array_split(order,range(GROUP_BATCH,len(order),GROUP_BATCH)):
            nat_count=min(NATURAL_BATCH,max(1,round(len(ids)/3)))
            ns=[]
            indexes=[]
            targets=[]
            for _ in range(nat_count):
                if cursor==len(nat_order):
                    nat_order=rng.permutation(len(natural))
                    cursor=0
                i=int(nat_order[cursor])
                cursor+=1
                row=natural[i]
                j=int(rng.integers(len(row["ids"])))
                ns.append((i,j))
                indexes.append(row["ids"][j])
                targets.append(row["target"])
            ix=ids.tolist()
            touched.extend(ix)
            if ep<4:
                prefix.extend(ix)
                n_prefix.extend([list(x) for x in ns])
                hashed.update(p.orjson.dumps(([groups[i]["id"] for i in ix],ns)))
            batches.append((paired_tensors([groups[i] for i in ix],device),
                            (indexes,torch.tensor(targets,device=device,dtype=torch.float32))))
            sides.append((ix,ns))
        assert sorted(touched)==list(range(512))
        epochs.append(dict(end=len(batches),sampler=rng.bit_generator.state))
    assert prefix==old["order"] and n_prefix==old["natural_order"]
    assert hashed.hexdigest()==tr["learning"]["sequence_sha"]
    dest=RAW/"sequence"/f"gen-{gen:02}.json.gz"
    save(dest,dict(gen=gen,groups=old["groups"],natural=old["natural"],batches=sides,
                   epochs=epochs,old=tr["learning"]["sampler_trace"],E4_sha256=hashed.hexdigest()))
    return batches,epochs,pin(dest),len(n_prefix)


def make_model(source,device,resume):
    original_state=load_checkpoint(source)
    model=p.value().model.to(device)
    model.load_state_dict(original_state["model"])
    assert sum(t.numel() for t in model.parameters())==154673
    opt=torch.optim.AdamW(model.parameters(),lr=LR,weight_decay=WEIGHT_DECAY)
    if resume:
        opt.load_state_dict(original_state["optimizer"])
        torch.set_rng_state(original_state["torch_rng"])
        if device=="cuda" and original_state["cuda_rng"] is not None:
            torch.cuda.set_rng_state(original_state["cuda_rng"])
    return model,opt


def acquire(kind,gen,model,opt,dose,seq,epoch,initial,source):
    t=perf_counter()
    state=dict(schema="sts2.rep14.loop1.1.dose.v1",arm=kind,gen=gen,epoch=dose,source=source,parent=initial,
              schedule=seq,model={k:t.detach().cpu().clone() for k,t in model.state_dict().items()},
              optimizer=opt.state_dict(),sampler=epoch["sampler"],sampler_start_next="original E4 generation parent",
              torch_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state() if torch.cuda.is_available() else None)
    ref=write_tensor(WEIGHTS/kind/f"gen-{gen:02}-e{dose:02}.pt",state)
    return ref,perf_counter()-t


def run_epoch_group(arm,gen,dose,container,data,batches,epochs,seq,source,initial,prior,history,device):
    t=perf_counter()
    model,opt=make_model(initial,device,prior)
    old=[x.detach().cpu().clone() for x in model.parameters()]
    marks=sorted({0,dose,*([i for i in (4,8,16,32,64) if i<=dose] if gen in (1,5,10) and arm!="E4-replay" else [])})
    curves=[]
    losses=[]
    iteration=0
    update_s=0.
    export_s=0.
    diag_s=0.
    for mark in marks:
        end=epochs[mark-1]["end"] if mark else 0
        run=perf_counter()
        for group,nat in batches[iteration:end]:
            if iteration%9==0 and time()+3>=cutoff("training"):
                raise TimeoutError("Dose trainer reached its training stop")
            losses.append(update(model,opt,data,group,nat))
            iteration+=1
        update_s+=perf_counter()-run
        run=perf_counter()
        metrics=diagnose(model,container,device,max_roots=512)
        archived=diagnose(model,history,device)
        diag_s+=perf_counter()-run
        movement=sum(float((a.detach().cpu()-b).square().sum()) for a,b in zip(model.parameters(),old,strict=True))**.5
        ref,seconds=acquire(arm,gen,model,opt,mark,seq,epochs[mark-1] if mark else {"sampler":None},initial,source)
        export_s+=seconds
        curves.append(dict(epoch=mark,steps=iteration,archive=ref,current=metrics["summary"],historical=archived["summary"],
                           parameter_l2=movement,learning=update_s,export=export_s))
    assert iteration==9*dose
    natural_exposures=epochs[dose-1]["end"]//9*171
    return dict(arm=arm,gen=gen,epochs=dose,steps=iteration,root_exposures=512*dose,
                natural_exposures=natural_exposures,ref=ref,parent=initial,source=source,sequence=seq,
                loss=losses,curve=curves,clip_count=sum(x[4]>10 for x in losses),elapsed=perf_counter()-t,
                update_s=update_s,export_s=export_s,diagnostic_s=diag_s)


def compare_replica(row, expected, container, device, history):
    trial=load_checkpoint(row["ref"])
    old=load_checkpoint(expected)
    assert trial["sampler"]==old["sampler"]
    a,b=trial["optimizer"],old["optimizer"]
    assert a["param_groups"]==b["param_groups"] and a["state"].keys()==b["state"].keys()
    opt_exact=all(torch.equal(a["state"][i][x],b["state"][i][x]) for i in a["state"] for x in a["state"][i])
    diff=max(float((trial["model"][k]-q).abs().max()) for k,q in old["model"].items())
    m,_=make_model(expected,device,False)
    fixed=diagnose(m,history,device)["summary"]
    expected_current=diagnose(m,container,device,max_roots=512)["summary"]
    error=max(abs(fixed[k]-row["curve"][-1]["historical"][k]) for k in ("abs_rmse","cc_rmse"))
    actual_error=max(abs(expected_current[k]-row["curve"][-1]["current"][k]) for k in ("abs_rmse","cc_rmse"))
    return dict(weights_exact=diff==0,optimizer_exact=opt_exact,max_parameter_difference=diff,
                current_metrics_max_diff=actual_error,historical_metrics_max_diff=error,
                weight_expected=expected,weight_replay=row["ref"])


def before_score(model,container,device):
    d=diagnose(model,container,device,max_roots=512)
    assert len(d["rows"])==512
    return d


def wait_guard(arm,gen,stops):
    if gen<=1:return True
    f=OUT/f"screen-{arm}-{gen-1:02}.json"
    while not f.is_file():
        if time()+40>=cutoff("training"):
            stops[arm]=dict(gen=gen,reason="screen_or_training_deadline")
            return False
        sleep(1)
    outcome=read(f)
    if outcome["stop"]:
        stops[arm]=dict(gen=gen,reason=outcome["stop"],previous=outcome["result"])
        return False
    return True


def main():
    started=perf_counter()
    setup()
    device="cuda" if torch.cuda.is_available() else "cpu"
    assert device=="cuda","Frozen E4 environment requires CUDA for exact engineering replay"
    base,points,history=original()
    latest={arm:base for arm in DOSES}
    state={arm:[] for arm in DOSES}
    equivalence={}
    stops={}
    read_stats=[]
    try:
        for gen,point in enumerate(points,1):
            if time()+50>=cutoff("training"):break
            ready0=perf_counter()
            tr=point["training"]
            container=load_checkpoint(tr["features"])
            old_parent=load_checkpoint(points[gen-2]["training"]["learning"]["weight"]) if gen>1 else None
            assert old_parent is None or old_parent["arm"]=="FIX" and old_parent["gen"]==gen-1
            batches,epochs,seq,n4=build_order(point,container,old_parent,device)
            data=tensorize(container["tensors"],device)
            read_stats.append(dict(gen=gen,features=tr["features"],sequence=seq,elapsed=perf_counter()-ready0))
            if gen in (1,10):
                init=base if gen==1 else points[gen-2]["training"]["learning"]["weight"]
                paper=run_epoch_group("E4-replay",gen,4,container,data,batches,epochs,seq,tr["features"],init,gen>1,history,device)
                validation=compare_replica(paper,tr["learning"]["weight"],container,device,history)
                equivalence[str(gen)]=dict(validation,sequence=seq,natural_prefix=n4)
                save(OUT/"e4-parity.json",equivalence)
                print("E4 replay",gen,validation,flush=True)
            earlier=dict(JB=base,E4=points[gen-2]["training"]["learning"]["weight"] if gen>1 else base,**latest)
            forward={}
            for arm,w in earlier.items():
                m,_=make_model(w,device,False)
                forward[arm]=dict(weight=w,**before_score(m,container,device))
            old,_=make_model(tr["learning"]["weight"],device,False)
            fp=RAW/"forward"/f"gen-{gen:02}.json.gz"
            save(fp,dict(gen=gen,timing="Before E16/E64 training; original E4 G(n-1) restored",
                         features=tr["features"],before=forward,E4_after=before_score(old,container,device)))
            save(OUT/f"forward-{gen:02}.json",dict(gen=gen,asset=pin(fp),
                 before={a:r["summary"] for a,r in forward.items()}))
            for arm,dose in DOSES.items():
                if arm in stops or not wait_guard(arm,gen,stops):continue
                estimate=state[arm][-1]["elapsed"] if state[arm] else dose*1.45
                if time()+min(estimate*1.35,150)+10>=cutoff("training"):
                    stops[arm]=dict(gen=gen,reason="training_planned_cutoff")
                    continue
                item=run_epoch_group(arm,gen,dose,container,data,batches,epochs,seq,tr["features"],
                                     latest[arm],gen>1,history,device)
                latest[arm]=item["ref"]
                state[arm].append(item)
                save(OUT/f"fit-{arm}-{gen:02}.json",item)
                print(arm,gen,dose,item["steps"],round(item["elapsed"],2),flush=True)
            save(OUT/"fit-progress.json",dict(arms=state,stops=stops,elapsed=perf_counter()-started,data=read_stats,
                                             gpu_peak_bytes=torch.cuda.max_memory_allocated(),base=base))
            if len(stops)==len(DOSES):break
    finally:
        save(OUT/"fit-complete.json",dict(arms={a:len(x) for a,x in state.items()},stops=stops,
             elapsed=perf_counter()-started,initial=base,data=read_stats,e4=equivalence))


if __name__=="__main__":
    main()
