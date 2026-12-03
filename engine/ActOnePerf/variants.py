"""Paired throughput and correctness checks at a fixed checkpoint and sampler position."""
import collections
from bench import *
def direct_diff(left,right):
    left=left.detach().cpu();right=right.detach().cpu()
    return float((left-right).abs().max()),bool(torch.equal(left,right))
def snapshot(model):return {k:v.detach().cpu().clone() for k,v in model.named_parameters()}
def optimizer_tensors(opt):
    return {f"{i}/{k}":v.detach().cpu().clone() for i,values in opt.state_dict()["state"].items() for k,v in values.items() if torch.is_tensor(v)}
def compare_maps(a,b):
    assert a.keys()==b.keys()
    pairs=[direct_diff(a[k],b[k]) for k in a]
    return dict(max_abs=max(d for d,e in pairs),bitwise_equal=all(e for d,e in pairs))
def probe(pool,path,mode,resume=False):
    m,opt,rng,old=reset(path);base=old["step"]
    h=hashlib.sha256();capture={};first={}
    parts=[16,16] if resume else [32]
    n=0
    for part_i,count in enumerate(parts):
        if part_i:
            m,opt,rng,_=reset(LOG/(mode+"-resume16.pt"))
        for data,ys in hosts(pool,rng,count,mode=="prefetch"):
            for a in (*data,np.asarray(ys,np.float32)):
                h.update(str((a.shape,a.dtype.str)).encode());h.update(a.tobytes())
            if n==0:
                def tap(name):
                    def hook(grad):capture[name]=grad.detach().clone()
                    return hook
                hooks=[p.register_hook(tap(k)) for k,p in m.named_parameters()]
                def forward(module,inputs,result):first["logits"]=result.detach().cpu().clone()
                hooks.append(m.register_forward_hook(forward))
            loss=update(m,opt,data,ys,"cuda",mode in ("transfer","prefetch"))
            if n==0:
                first["loss"]=loss.cpu().clone()
                for hook in hooks:hook.remove()
                grads={k:g.cpu() for k,g in capture.items()};first_update=snapshot(m)
            if mode=="baseline":loss.item()
            n+=1
        if resume and part_i==0:
            store_state(LOG/(mode+"-resume16.pt"),state(m,opt,rng,old,base+n))
    rng_state=rng.getstate()
    data,_=source_batch(pool,rng)
    with torch.no_grad():prediction=m(*[x.to("cuda") for x in cpu_tensors(data)]).sigmoid().cpu()
    return dict(first=first,grad=grads,first_update=first_update,params=snapshot(m),moments=optimizer_tensors(opt),
                prediction={"fixed_next":prediction},samples=h.hexdigest(),rng=rng_state)
def equivalent(a,b):
    keys=("first","grad","first_update","params","moments","prediction")
    errors={k:compare_maps(a[k],b[k]) for k in keys}
    return dict(errors=errors,samples_equal=a["samples"]==b["samples"],rng_equal=a["rng"]==b["rng"],
         sample_sha256=a["samples"],accepted=a["samples"]==b["samples"] and a["rng"]==b["rng"] and all(x["max_abs"]<=1e-5 for x in errors.values()))
def run(pool,panel,path):
    modes=["baseline","deferred","transfer","prefetch"]
    ref=probe(pool,path,"baseline");equiv={}
    for mode in modes:
        candidate=probe(pool,path,mode)
        equiv[mode]=equivalent(ref,candidate)
        equiv[mode]["resume"]=equivalent(candidate,probe(pool,path,mode,True))
    emit("equivalence",equiv)
    accepted=[m for m in modes if m=="baseline" or (equiv[m]["accepted"] and equiv[m]["resume"]["accepted"])]
    rows=[read(OUT/"baseline.json")]
    # Interleave two reverse-order passes, then compare the extremes once more.
    for index,mode in enumerate(["deferred","transfer","prefetch","prefetch","transfer","deferred","baseline"]):
        if time.time()>DEADLINE-340:break
        if mode not in accepted:continue
        rows.append(run_block(pool,panel,path,mode,f"exclusive-{index}-{mode}"))
        emit("exclusive",rows)
    med=lambda m:float(np.median([r["total_s"] for r in rows if r["mode"]==m]))
    best=min({r["mode"] for r in rows},key=med)
    for index,mode in enumerate([best,"baseline"]):
        if time.time()>DEADLINE-340:break
        rows.append(run_block(pool,panel,path,mode,f"exclusive-check-{index}"))
        emit("exclusive",rows)
    best=min((m for m in accepted if any(r["mode"]==m for r in rows)),key=med)
    emit("choice",dict(mode=best,criterion="Lowest exclusive median complete 256-update window among accepted variants",
                        median_seconds={m:med(m) for m in accepted if any(r["mode"]==m for r in rows)}))
