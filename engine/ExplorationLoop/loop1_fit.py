"""Finite-exposure training of the unchanged CombatValue network on native HP."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from statistics import fmean
from time import perf_counter,time

import numpy as np
import torch

from loop1_paths import LOOP0,OUT,RAW,WEIGHTS,cutoff,open_pin,pin,read,save,sha
from pipeline import MenuRows,digest,p
from loop_analyze import load_root,labels
from search_census import rank

LR=.00035
WEIGHT_DECAY=.01
EPOCHS=4
GROUP_BATCH=60
NATURAL_BATCH=20
SCALE=8.
SEED=1412026
SCHEMA="sts2.rep14.loop1.c.v1"


def setup():
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(SEED)


def write_tensor(path,state):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(".partial")
    torch.save(state,temp)
    temp.replace(path)
    return pin(path)


class CData:
    def __init__(self):
        self.encoder=MenuRows()
        self.rows=[]
        self.groups=2
        self.hp=[]
        self.cache={}

    def add(self,board,deck):
        if board.get("terminal"):return -1
        assert "bag" in board and not any(k in board for k in ("rng","hidden_draw","draw_order"))
        key=digest((board,deck))
        if key in self.cache:return self.cache[key]
        rows=self.encoder
        try:
            tokens=[rows.card(c) for c in deck]
            x=rows.encode(board,tokens,p.orjson.dumps(deck))
        finally:
            rows.menu_ids.clear()
        self.groups=max(self.groups,len(board["enemies"])+1)
        self.cache[key]=len(self.rows)
        self.rows.append(x)
        self.hp.append(board["hp"])
        return self.cache[key]

    def tensors(self):
        padded=np.zeros((len(self.rows)+1,max(map(len,self.rows),default=1)),dtype=np.int32)
        for i,row in enumerate(self.rows,start=1):padded[i,:len(row)]=row
        return dict(table=torch.tensor(self.encoder.table,dtype=torch.float32),
                    rows=torch.from_numpy(padded),groups=self.groups,
                    hp=torch.tensor([0,*self.hp],dtype=torch.float32))


def candidates(data,group):
    targets=[]
    ids=[]
    label_rows=group["labels"]
    draws=len(group["keys"])
    assert draws in (4,8)
    for route in group["mix"]["routes"]:
        records=sorted((x for x in label_rows if x["candidate"]==route["id"]),key=lambda x:x["i"])
        end=route["endpoint"]
        terminal=bool(end.get("terminal"))
        assert len(records)==(1 if terminal else draws)
        assert all(x["verified"] and x["proof"]["status"]=="verified" for x in records)
        assert [x["sample"] for x in records]==group["keys"][:len(records)]
        values=[x["fight"]["hp"] for x in records]
        if terminal:
            assert values[0]==end["hp"]
            values*=draws
        ids.append(data.add(end,group["public"]["deck"]))
        targets.append(values)
    assert any(i>=0 for i in ids)
    assert len(ids)==2 and len(targets)==2
    return ids,targets


def make_cache(path,rows,selected,source):
    if path.exists():
        c=torch.load(path,weights_only=False,map_location="cpu")
        assert c["source"]==source
        return c,pin(path)
    t=perf_counter()
    code=CData()
    groups=[]
    nat=[]
    for row in rows:
        assert row["verified"]
        record=row.get("group")
        if record and record["root"]["id"] in selected:
            a,b=candidates(code,record)
            groups.append(dict(id=record["root"]["id"],seed=row["seed"],room=record["root"]["room"],
                               c=a,y=b,score_gap=record["mix"]["score_gap"],hp=record["public"]["board"]["hp"],
                               mode=record["mix"]["mode"],redundant=record["mix"]["redundancy"]))
        f=row["fight"]
        if f["cs"]:
            assert len({k for k,_ in f["cs"]})==len(f["cs"])
            nat.append(dict(seed=row["seed"],offset=row["offset"],room=row["room"],
                            ids=[code.add(c,row["deck"]) for _,c in f["cs"]],target=f["hp"]))
    assert len(groups)==len(selected) and len({x["seed"] for x in nat})==len(nat)
    assert all(x>=0 for r in nat for x in r["ids"])
    result=dict(groups=groups,natural=nat,tensors=code.tensors(),source=source,seconds=perf_counter()-t)
    return result,write_tensor(path,result)


def development():
    cache=RAW/"features"/"historic-dev.pt"
    report=OUT/"historical-diagnostic.json"
    formal=LOOP0/"formal.json"
    source=sha(formal)
    if cache.exists() and report.exists():
        result=torch.load(open_pin(read(report)["features"]),weights_only=False,map_location="cpu")
        assert result["source"]==source
        return result
    prospective=read(formal)
    source_rows=prospective["roots"]
    picks=[]
    for room in ("Ordinary","Elite","Boss"):
        rows=[r for r in source_rows if r["room"]==room and r["panel"]=="representative"]
        picks.extend(sorted(rows,key=lambda r:rank("loop1-historical-validation",r["id"]))[:16])
    bank=CData()
    outputs=[]
    for row in picks:
        spec,truth,term=load_root(row,8,"formal")
        a,b=spec["policies"]["M"][:2]
        ids=[bank.add(spec["choices"][x]["endpoint"],spec["public"]["deck"]) for x in (a,b)]
        fit=[labels(truth,term,8,96,"primary",x) for x in (a,b)]
        hold=[labels(truth,term,8,96,"holdout",x) for x in (a,b)]
        outputs.append(dict(id=row["id"],room=row["room"],seed=row["seed"],c=ids,
                            y=[[t[0] for t in a] for a in fit],hold=hold))
    result=dict(source=source,groups=outputs,tensors=bank.tensors())
    ref=write_tensor(cache,result)
    save(report,dict(features=ref,worlds=len({x["seed"] for x in outputs}),
                     roots=[{k:r[k] for k in ("id","room","seed")} for r in outputs],
                     teacher="historical J-B-O96, independent holdout; development diagnostics only"))
    return result


def tensorize(xs,device):
    return {k:t.to(device) if isinstance(t,torch.Tensor) else t for k,t in xs.items()}


def model_values(model,data,ids,fixed):
    # Index zero corresponds to padding. Fixed terminal values have no gradient.
    x=torch.as_tensor(ids,dtype=torch.long,device=data["rows"].device)
    y=fixed.clone()
    use=x>=0
    if use.any():
        i=x[use]+1
        y[use]=data["hp"][i]-model(data["table"],data["rows"][i],data["groups"])
    return y


def paired_tensors(choices,device):
    ids=[v for r in choices for v in r["c"]]
    paths=np.asarray([r["y"] for r in choices],dtype=np.float32)
    abs_y=torch.from_numpy(paths.mean(2).reshape(-1)).to(device)
    diff_y=torch.from_numpy((paths[:,0]-paths[:,1]).mean(1)).to(device)
    return ids,abs_y,diff_y


@torch.inference_mode()
def diagnose(model,container,device,max_roots=192):
    data=tensorize(container["tensors"],device)
    groups=container["groups"]
    if len(groups)>max_roots:
        groups=sorted(groups,key=lambda r:rank("loop1-current-diagnostic",r["id"]))[:max_roots]
    metrics={}
    for j in range(0,len(groups),48):
        r=groups[j:j+48]
        ids,abs_y,_=paired_tensors(r,device)
        values=model_values(model,data,ids,abs_y).reshape(-1,2).cpu().numpy()
        for example,y in zip(r,values,strict=True):
            empirical=np.array(example["y"]).mean(1)
            valid=np.array(example["c"])>=0
            delta=float(y[0]-y[1])
            realized=float(empirical[0]-empirical[1])
            alt=int(delta<0)
            result=dict(abs_error=(y[valid]-empirical[valid]).tolist(),values=y.tolist(),delta=delta,realized=realized,
                        selection=alt)
            if "hold" in example:
                left,right=example["hold"]
                result["held_gain"]=fmean(b[0]-a[0] for a,b in zip(left,right,strict=True)) if alt else 0.
                result["rescue"]=sum(not a[1] and b[1] for a,b in zip(left,right,strict=True)) if alt else 0
                result["added"]=sum(a[1] and not b[1] for a,b in zip(left,right,strict=True)) if alt else 0
            metrics[example["id"]]=dict(result,room=example["room"],seed=example["seed"])
    err=[x for m in metrics.values() for x in m["abs_error"]]
    diff=[m["delta"]-m["realized"] for m in metrics.values()]
    nonzero=[m for m in metrics.values() if m["delta"] and m["realized"]]
    near=[m for m in nonzero if abs(m["realized"])<=2.]
    summary=dict(roots=len(metrics),C=len(err),abs_rmse=float(np.square(err).mean()**.5),
                 abs_mae=float(np.abs(err).mean()),abs_bias=fmean(err),
                 cc_rmse=float(np.square(diff).mean()**.5),cc_mae=float(np.abs(diff).mean()),
                 nonzero=len(nonzero),agree=sum(m["delta"]*m["realized"]>0 for m in nonzero),
                 near_nonzero=len(near),near_agree=sum(m["delta"]*m["realized"]>0 for m in near),
                 selected=sum(m["selection"] for m in metrics.values()))
    if "hold" in groups[0]:
        from analysis_search import cluster_interval
        y=[dict(m,gain=m["held_gain"]) for m in metrics.values()]
        summary["held_gain"],summary["held_ci95"]=cluster_interval(y)
        summary["rescue"]=sum(m["rescue"] for m in y)
        summary["added"]=sum(m["added"] for m in y)
    return dict(summary=summary,rows=metrics)


def update(model,opt,data,group_args,natural_args):
    ids,abs_y,diff_y=group_args
    nat_code,nat_y=natural_args
    opt.zero_grad(set_to_none=True)
    y=model_values(model,data,ids,abs_y).reshape(-1,2)
    n=model_values(model,data,nat_code,nat_y)
    group=(y.flatten().sub(abs_y).div(SCALE).square()).reshape(-1,2).mean()
    natural=n.sub(nat_y).div(SCALE).square().mean()
    relative=(y[:,0].sub(y[:,1]).sub(diff_y).div(SCALE).square()).mean()
    loss=.75*group+.25*natural+relative
    if not torch.isfinite(loss):raise ValueError("Nonfinite value loss")
    loss.backward()
    gradient=torch.nn.utils.clip_grad_norm_(model.parameters(),10.,error_if_nonfinite=True)
    opt.step()
    return [float(t.detach()) for t in (loss,group,natural,relative,gradient)]


def fit(arm,gen,container,feature_ref,initial,prior,history,stage,restore_probe=False,diagnostic_roots=192):
    now=perf_counter()
    device="cuda" if torch.cuda.is_available() else "cpu"
    if device=="cuda":torch.cuda.reset_peak_memory_stats()
    model=p.value().model.to(device)
    state=torch.load(open_pin(initial),weights_only=False,map_location="cpu")
    model.load_state_dict(state["model"])
    assert sum(t.numel() for t in model.parameters())==154673
    optimizer=torch.optim.AdamW(model.parameters(),lr=LR,weight_decay=WEIGHT_DECAY)
    rng=np.random.default_rng(SEED)
    if prior:
        assert state["schema"]==SCHEMA and state["gen"]==gen-1 and state["arm"]==arm
        optimizer.load_state_dict(state["optimizer"])
        rng.bit_generator.state=state["sampler"]
        torch.set_rng_state(state["torch_rng"])
        if device=="cuda":torch.cuda.set_rng_state(state["cuda_rng"])
    groups=container["groups"]
    natural=container["natural"]
    data=tensorize(container["tensors"],device)
    start=diagnose(model,container,device,max_roots=diagnostic_roots)
    dev_start=diagnose(model,history,device)
    initial_values=[v.detach().cpu().clone() for v in model.parameters()]
    samples=[]
    losses=[]
    probe=None
    nat_seq=[]
    n_batches=0
    hashes=sha256()
    min_gap=25
    for epoch in range(EPOCHS):
        order=rng.permutation(len(groups))
        natural_order=rng.permutation(len(natural))
        nat_step=0
        for ids in np.array_split(order,range(GROUP_BATCH,len(order),GROUP_BATCH)):
            if time()+min_gap>=cutoff("training"):
                raise TimeoutError("Training cutoff reached before a complete generation")
            nat_count=min(NATURAL_BATCH,max(1,round(len(ids)/3)))
            cbs=[]
            cy=[]
            for _ in range(nat_count):
                if nat_step==len(natural_order):
                    natural_order=rng.permutation(len(natural))
                    nat_step=0
                i=int(natural_order[nat_step])
                nat_step+=1
                row=natural[i]
                j=int(rng.integers(len(row["ids"])))
                cbs.append(row["ids"][j])
                cy.append(row["target"])
                nat_seq.append((i,j))
            indices=[int(i) for i in ids]
            symbols=[groups[i]["id"] for i in indices]
            hashes.update(p.orjson.dumps((symbols,nat_seq[-nat_count:])))
            args=paired_tensors([groups[i] for i in indices],device)
            n_args=(cbs,torch.tensor(cy,dtype=torch.float32,device=device))
            if restore_probe and n_batches==1:
                point=WEIGHTS/stage/arm/"optimizer-probe.pt"
                ref=write_tensor(point,dict(model=model.state_dict(),optimizer=optimizer.state_dict(),
                                            sampler=rng.bit_generator.state,torch_rng=torch.get_rng_state()))
                fresh=torch.load(open_pin(ref),weights_only=False,map_location=device)
                copied=p.value().model.to(device)
                copied.load_state_dict(fresh["model"])
                other=torch.optim.AdamW(copied.parameters(),lr=LR,weight_decay=WEIGHT_DECAY)
                other.load_state_dict(fresh["optimizer"])
                recovered=update(copied,other,data,args,n_args)
            values=update(model,optimizer,data,args,n_args)
            if restore_probe and n_batches==1:
                assert recovered==values and all(torch.equal(a,b) for a,b in zip(copied.parameters(),model.parameters(),strict=True))
                probe=dict(weight=ref,exact=True,loss=values)
            losses.append(values)
            samples.extend(indices)
            n_batches+=1
    assert Counter(samples)==dict.fromkeys(range(len(groups)),EPOCHS)
    after=diagnose(model,container,device,max_roots=diagnostic_roots)
    dev=diagnose(model,history,device)
    learned={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
    restored=p.value().model
    restored.load_state_dict(learned)
    cpu=diagnose(restored,history,"cpu")
    agreement=max(abs(a-b) for k,x in dev["rows"].items()
                  for a,b in zip(x["values"],cpu["rows"][k]["values"],strict=True))
    assert agreement<.0005,(arm,gen,agreement)
    difference=sum(float((v.detach().cpu()-w).square().sum()) for v,w in zip(model.parameters(),initial_values,strict=True))**.5
    assert difference>0
    state=dict(schema=SCHEMA,arm=arm,gen=gen,stage=stage,source=feature_ref,
               parent=initial,model=learned,optimizer=optimizer.state_dict(),sampler=rng.bit_generator.state,
               torch_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state() if device=="cuda" else None,
               order=hashes.hexdigest())
    weight=write_tensor(WEIGHTS/stage/arm/f"gen-{gen:02}.pt",state)
    stats=dict(weight=weight,device=device,state_parent=initial,updates=n_batches,
               group_presentations=len(samples),natural_presentations=len(nat_seq),
               unique_natural_presentations=len({i for i,_ in nat_seq}),parameter_l2=difference,
               gpu_peak_bytes=torch.cuda.max_memory_allocated() if device=="cuda" else 0,
               cpu_value_difference_HP=agreement,seconds=perf_counter()-now,probe=probe,
               losses=losses,before=start,after=after,historical_before=dev_start,historical=dev,
               sequence_sha=hashes.hexdigest(),sampler_trace=pin_trace(stage,arm,gen,groups,samples,natural,nat_seq))
    return stats


def pin_trace(stage,arm,gen,groups,samples,natural,ns):
    file=RAW/"training"/stage/arm/f"gen-{gen:02}-sampler.json.gz"
    save(file,dict(groups=[r["id"] for r in groups],order=samples,
                   natural=[(r["seed"],r["offset"]) for r in natural],natural_order=ns))
    return pin(file)
