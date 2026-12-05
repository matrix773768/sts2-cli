"""Device acceptance and recoverable formal T0 v2 optimization."""
from argparse import ArgumentParser
from collections import Counter
from itertools import islice
from time import time, perf_counter, sleep
import math

import numpy as np
import torch

from study_paths import (ARCH, BASE, INIT, OLD, OUT, RAW, RULES, SCHEMA, SEED, STEPS,
                         cutoff, read, save, seal, sha)
from checkpoints_v2 import DEPLOYMENT, TRAINING, atomic_save, deploy, identity, initial, validate
from encode_corpus import Cache, SHARDS
from corpus_io import DEPLOYED, manifest, legacy_shard, branch_shard
from public_v2 import PublicEncoder
from sampling import Sampler, correctness, objective

LR=.00035


def settings():
    torch.set_num_interop_threads(1)
    torch.set_float32_matmul_precision("highest")
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.manual_seed(SEED)
    if torch.cuda.is_available(): torch.cuda.manual_seed_all(SEED)


def parity(cache):
    raw,cat=manifest()
    fs=read(OUT/"cache-index.json")["files"]
    # Sample distinct source regions and both rooms by the exact ordinal in
    # each independently pinned stream. The sampler never sees these facts.
    limits=[i*max(0,len(fs)-1)//11 for i in range(12)]
    starts=np.cumsum([0,*[f["rows"] for f in fs]])
    tests=0
    seen=Counter()
    for i in sorted(set(limits)):
        f=fs[i];kind,num=f["file"].split("/")[-1].removesuffix(".npz").split("-")
        loc=int(num)*SHARDS
        refs=(cat["natural"] if kind=="natural" else raw["shards"])[loc:loc+SHARDS]
        gen=(x for ref in refs for x in (legacy_shard(ref) if kind=="natural" else branch_shard(ref,raw["identity"])))
        n=min(96,f["rows"])
        loaded=list(islice(gen,n))
        select=np.sort(np.random.default_rng(SEED+i).choice(n,min(8,n),replace=False))
        sub=[loaded[j] for j in select]
        boards,decks,labels,meta=zip(*sub,strict=True)
        b,y=cache.batch(starts[i]+select)
        q=PublicEncoder().prepare_pairs(boards,decks).batch
        torch.testing.assert_close(y,torch.tensor(labels,dtype=torch.float32),rtol=0,atol=0)
        used=b.indices!=0
        assert torch.equal(used,q.indices!=0)
        assert torch.equal(b.table[b.indices.long()][used],q.table[q.indices.long()][used])
        for k in ("rows","weights","windows","moves","alive","conditions"):
            assert torch.equal(getattr(b,k),getattr(q,k)),k
        assert np.array_equal(cache.meta[starts[i]+select],np.asarray(meta))
        seen.update(str(x[0]) for x in meta)
        tests+=len(sub)
    assert len(seen)==2
    return dict(exact_C=tests,room_rows=dict(seen))


def optimizer(model):
    return torch.optim.AdamW(model.parameters(),lr=LR,weight_decay=.01)


def update(model,opt,cache,ids,device,monitor=False):
    b,target=cache.batch(ids,device)
    opt.zero_grad(set_to_none=True)
    if monitor:
        pred,diag=model(b,diagnostics=True)
    else:
        pred=model(b)
    loss,g,m,c,n=objective(pred,target)
    loss.backward()
    grad=torch.nn.utils.clip_grad_norm_(model.parameters(),10.,error_if_nonfinite=True)
    opt.step()
    value=loss.item()
    if not math.isfinite(value):
        raise ValueError("Non-finite optimizer update")
    if not monitor:
        return value,None
    with torch.no_grad():
        def mean2(x): return float(x.square().mean())
        metrics=dict(loss=value,G_mean_mse=mean2(m),G_centered_mse=mean2(c),G_pair_mse=8/3*mean2(c),
            G_mse=mean2(g),N_mse=mean2(n),graduate_norm=float(grad),
            elite_G=mean2(g[:8]),boss_G=mean2(g[8:]),elite_N=mean2(n[:48]),boss_N=mean2(n[48:]))
        for name,z in (("elite",slice(0,8)),("boss",slice(8,16))):
            metrics.update({name+"_G_mean":mean2(m[z]),name+"_G_centered":mean2(c[z])})
        delta=diag["delta"].detach()
        metrics.update(delta_mean=float(delta.mean()),delta_sd=float(delta.std(unbiased=False)),
                       delta_abs_p95=float(delta.abs().quantile(.95)),
                       parameter_norm=float(torch.linalg.vector_norm(torch.cat([p.reshape(-1) for p in model.parameters()]))))
    return value,metrics


def benchmark(cache,device,n=54):
    sampler=Sampler(cache)
    model=initial().to(device).train()
    opt=optimizer(model)
    if device=="cuda": torch.cuda.reset_peak_memory_stats()
    for _ in range(6): update(model,opt,cache,sampler.next(),device)
    if device=="cuda": torch.cuda.synchronize()
    start=perf_counter()
    for i in range(n):
        v,_=update(model,opt,cache,sampler.next(),device)
        assert math.isfinite(v)
    if device=="cuda":torch.cuda.synchronize()
    wall=perf_counter()-start
    # The temporary learned tensors must export cleanly and produce finite CPU scores.
    checkpoint={k:x.detach().cpu() for k,x in model.state_dict().items()}
    cpu=initial().eval()
    cpu.load_state_dict(checkpoint,strict=True)
    with torch.inference_mode():
        b,y=cache.batch(sampler.next())
        assert torch.isfinite(cpu(b)).all()
    peak=torch.cuda.max_memory_allocated() if device=="cuda" else 0
    held=torch.cuda.max_memory_reserved() if device=="cuda" else 0
    return dict(updates=n,seconds=wall,updates_per_second=n/wall,C_per_second=n/wall*160,
                device=device,fp32=True,threads=torch.get_num_threads(),allocated_peak=peak,reserved_peak=held)


def dataset_stats(cache):
    from collections import Counter
    by={}
    for (r,p), ids in cache.pools.items():
        rows=(ids[:,None]+np.arange(4)).ravel() if p=="G" else ids
        met=cache.meta[rows];y=cache.targets[rows]
        worlds=Counter(int(w) for w in met[:,2])
        by[f"{r}/{p}"]=dict(units=len(ids),C=len(rows),worlds=len(worlds),
            largest_world_C=max(worlds.values()),encounter_codes=dict(Counter(map(str,met[:,6].tolist()))),
            roles=dict(Counter(map(str,met[:,5].tolist()))),deaths=int((met[:,8]==0).sum()),
            label_mean=float(y.mean()),label_std=float(y.std()),label_min=float(y.min()),label_max=float(y.max()),
            label_q=np.quantile(y,[.05,.50,.95]).tolist())
    all_ids=np.concatenate([((k[:,None]+np.arange(4)).ravel() if p=="G" else k) for (_,p),k in cache.pools.items()])
    return dict(pools=by,aliases_excluded=cache.aliases,registered_rows=len(cache.meta),
                unique_source_worlds=len(np.unique(cache.meta[all_ids,2])),cache_memory_bytes=cache.bytes,
                max_shapes=cache.maxima)


def save_point(model,opt,sampler,device,step,losses):
    weights={k:p.detach().cpu() for k,p in model.state_dict().items()}
    state=dict(identity=identity(TRAINING,step),weights=weights,optimizer=opt.state_dict(),
               sampler=sampler.state(),cpu_rng=torch.get_rng_state(),
               gpu_rng=torch.cuda.get_rng_state() if device=="cuda" else None,device=device,curve=losses)
    job=atomic_save(RAW/"checkpoints"/f"train-{step:05}.pt",state)
    deployed=atomic_save(RAW/"checkpoints"/f"deploy-{step:05}.pt",dict(identity=identity(DEPLOYMENT,step),weights=weights))
    receipt=dict(step=step,training=job,deployment=deployed,coverage=sampler.coverage(),elapsed=time())
    save(OUT/"points"/f"{step:05}.json",receipt)
    return receipt


def load_point(cache,device,model,opt,sampler,receipt):
    path=RAW/receipt["training"]["path"]
    assert sha(path)==receipt["training"]["sha256"]
    state=torch.load(path,map_location=device,weights_only=False)
    assert state["device"]==device
    model.load_state_dict(validate(state,TRAINING,receipt["step"]),strict=True)
    opt.load_state_dict(state["optimizer"])
    sampler.restore(state["sampler"])
    torch.set_rng_state(state["cpu_rng"].cpu())
    if device=="cuda":
        torch.cuda.set_rng_state(state["gpu_rng"].cpu())
    return state["curve"]


def run(preflight_only=False):
    while not (OUT/"cache-index.json").exists():
        if time()+70>=cutoff("training_stop"): raise TimeoutError("No complete training cache")
        sleep(4)
    settings()
    torch.set_num_threads(4)
    t=perf_counter()
    cache=Cache()
    merged=perf_counter()-t
    dev_note=OUT/"device.json"
    if dev_note.exists():
        info=read(dev_note)
        assert info["cache"]==cache.identity
        device=info["device"]
    else:
        checks=correctness()
        verified=parity(cache)
        # Test deterministic sampler checkpointing before actual starts.
        c=Sampler(cache); draw=c.next()
        assert draw.size==160 and len(np.unique(draw))==160
        c2=Sampler(cache); c2.restore(__import__("copy").deepcopy(c.state()))
        assert np.array_equal(c.next(),c2.next())
        torch.set_num_threads(4)
        result={"CPU":benchmark(cache,"cpu")}
        if torch.cuda.is_available():
            torch.set_num_threads(1)
            result["GPU"]=benchmark(cache,"cuda")
        device=max(result.values(),key=lambda d:d["updates_per_second"])["device"]
        info=dict(cache=cache.identity,cache_merge_wall=merged,cache_acceptance=verified,checks=checks,
                  stats=dataset_stats(cache),tested=result,device=device,
                  estimated_32768_seconds=32768/max(x["updates_per_second"] for x in result.values()))
        seal(dev_note,info)
        print("Device",device, {n:round(v["updates_per_second"],2) for n,v in result.items()},flush=True)
    if preflight_only:
        return
    torch.set_num_threads(1 if device=="cuda" else 4)
    assert (OUT/"panel-freeze.json").is_file() and (OUT/"new-dev-index.json").is_file()
    training=dict(base=BASE,seed=SEED,schema=SCHEMA,architecture=ARCH,arm="T0",init=INIT,old=OLD,
        rules=RULES,device=device,mixed_precision=False,TF32=False,cache=cache.identity,
        document=sha(OUT.parents[2]/"docs/m1-rep-12-temp-2b-research-contract.md"),
        batch=160,optimizer="AdamW",weight_decay=.01,lr=LR,clip=10.,new_dev_contract=sha(OUT/"new-dev-contract.json"),
        eval_panels=sha(OUT/"panel-freeze.json"), checkpoints=list(STEPS),max_updates=32768,
        sampler=dict(groups_per_room=8,points_per_room=48,replacement=False,group_world_lookahead=64),
        objective=dict(G=.4,N=.6,relative=3))
    seal(OUT/"training-freeze.json",training)
    model=initial().to(device).train()
    opt=optimizer(model); sampler=Sampler(cache)
    receipts=sorted((OUT/"points").glob("*.json"))
    curves=[]
    if receipts:
        last=read(receipts[-1]);step=last["step"]
        curves=load_point(cache,device,model,opt,sampler,last)
    else:
        step=0
        new=save_point(model,opt,sampler,device,0,curves)
        cpu=deploy(new)
        board,_=cache.batch(sampler.next())
        with torch.inference_mode(): assert torch.isfinite(cpu(board)).all()
        sampler=Sampler(cache)
    start=perf_counter()
    step_start=step
    runtime=[]
    while step<32768 and time()+45<cutoff("training_stop"):
        ids=sampler.next()
        step+=1
        t=perf_counter()
        v,record=update(model,opt,cache,ids,device,monitor=(step%32==0 or step in STEPS))
        runtime.append(perf_counter()-t)
        if record:
            record.update(step=step,elapsed=perf_counter()-start,
                          update_rate=len(runtime)/sum(runtime),session_start_step=step_start)
            curves.append(record)
        if step%128==0 or step in STEPS:
            save(OUT/"training-live.json",dict(step=step,curve=curves,device=device,rate=len(runtime)/sum(runtime)))
        if step in STEPS:
            save_point(model,opt,sampler,device,step,curves)
            print("Step",step,"loss",round(v,5),"updates/s",round(len(runtime)/sum(runtime),3),flush=True)
        elif step%512==0:
            print("Step",step,"loss",round(v,5),flush=True)
    if step not in STEPS:
        save_point(model,opt,sampler,device,step,curves)
    save(OUT/"training-end.json",dict(step=step,device=device,curve=curves,coverage=sampler.coverage(),
                                    elapsed=perf_counter()-start,stop="target" if step==32768 else "deadline"))

if __name__=="__main__":
    q=ArgumentParser()
    q.add_argument("--preflight-only",action="store_true")
    run(q.parse_args().preflight_only)
