"""Matched round-robin FP32 training with atomic recovery at bounded intervals."""
from argparse import ArgumentParser
from datetime import datetime
from time import perf_counter, time

import numpy as np
import torch

from capacity_study import (
    ARM_ORDER, BASE, BLOCK, OUT, PILOT, POINTS, RAW, cutoff, lr, pilot_model, read, receipt, save, seal, sha,
    verify_asset,
)
from data import open_corpus, pack, transfer
from model import architecture
from optimize import adam, group_delta, norm, observe, rms, settings, stats, tensor_digest
from sampling import Sampler, objective
from study_paths import OLD, SEED


def identity(arm, cache, count, role):
    return dict(study="REP-17-CAPACITY-1",role=role,arm=arm,updates=count,cache=cache.identity,
                contract=sha(OUT/"training-freeze.json"),old_sha256=OLD)


def tensor_file(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".partial")
    torch.save(payload,temp)
    temp.replace(path)
    return receipt(path)


def point(arm, n):
    return OUT/"points"/arm/f"{n:06}.json"


def checkpoint(arm, n, model, opt, sampler, curve, batches, cache):
    root = RAW/"weights"/arm
    start = perf_counter()
    weights = model.state_dict()
    state = dict(identity=identity(arm,cache,n,"recovery"),model=weights,optimizer=opt.state_dict(),
                 sampler=sampler.state(),cpu_rng=torch.get_rng_state(),gpu_rng=torch.cuda.get_rng_state(),
                 presentations=n*160,curve=curve,batches=batches)
    recovered = tensor_file(root/f"train-{n:06}.pt",state)
    deploy = None
    if n in POINTS:
        deploy = tensor_file(root/f"score-{n:06}.pt",
            dict(identity=identity(arm,cache,n,"CPU-FP32-score"),weights={k:v.detach().cpu() for k,v in weights.items()}))
    msg = dict(arm=arm,updates=n,presentations=n*160,training=recovered,deployment=deploy,
               coverage=sampler.coverage(),batch_blocks=batches,summary=curve[-1] if curve else None,
               save_s=perf_counter()-start)
    if deploy:
        save(point(arm,n),msg)
    save(OUT/"latest"/f"{arm}.json",msg)


def restore(arm, cache, info):
    started = perf_counter()
    n = info["updates"]
    obj = torch.load(verify_asset(info["training"]),map_location="cpu",weights_only=False)
    assert obj["identity"]==identity(arm,cache,n,"recovery") and obj["presentations"]==160*n
    model = architecture(arm).cuda()
    model.load_state_dict(obj["model"],strict=True)
    opt = adam(model,"B")
    opt.load_state_dict(obj["optimizer"])
    sampler = Sampler(cache)
    sampler.restore(obj["sampler"])
    torch.set_rng_state(obj["cpu_rng"])
    torch.cuda.set_rng_state(obj["gpu_rng"])
    assert opt.param_groups[0]["lr"]==lr(n)
    torch.cuda.synchronize()
    return model,opt,sampler,obj["curve"],obj["batches"],perf_counter()-started


def do_update(model, opt, cache, ids, measure=False):
    started = perf_counter()
    args, target = transfer(pack(cache,ids),"cuda")
    opt.zero_grad(set_to_none=True)
    loss, g, mean, centered, n = objective(model(*args),target)
    (loss/64).backward()
    layers = {}
    if measure:
        for k, m in model.named_children():
            layers[k] = norm(p.grad for p in m.parameters())
        for k in ("encode","player","enemy","read"):
            module = getattr(model,k)
            if len(module)==4:
                layers[k+".residual.first"] = norm(p.grad for p in module[-1].branch[0].parameters())
                layers[k+".residual.last"] = norm(p.grad for p in module[-1].branch[2].parameters())
    grad = torch.nn.utils.clip_grad_norm_(model.parameters(),10.,error_if_nonfinite=True)
    opt.step()
    values = [loss.detach(), grad]
    if measure:
        values.extend((mean.detach().square().mean(),centered.detach().square().mean(),
                       group_delta(g.detach().flatten()).square().mean(),n.detach().square().mean()))
    vals = torch.stack(values).tolist()
    if not np.isfinite(vals).all():
        raise FloatingPointError(vals)
    return vals, layers, perf_counter()-started


def initialized(cache):
    old = read(PILOT/"frozen-assets.json")["old_C"]
    verify_asset(old)
    seeds = read(PILOT/"fixed-menus.json")["deployment"]
    seal(OUT/"training-freeze.json",dict(base=BASE,old=old,initial=seeds,cache=cache.identity,
        pilot_archive=sha(PILOT/"archive.json"),seed=SEED,points=list(POINTS),block=BLOCK,
        schedule=[[1,65536,.00035],[65537,131072,.0001]],loss_scale=64.,clip=10.,weight_decay=.01,
        precision="FP32, AMP false, TF32 false",batch=160,pools=["Elite G8","Elite N48","Boss G8","Boss N48"],
        objective="TEMP-2B lambda=3, G .4 N .6",reference="historical old C + U5313 + O96"))


def measure_panel(model, opt, cache, arm, ids, n, probe, probe_target, starting):
    pre, before_repr = observe(model,probe,arm)
    params = {k:[p.detach().clone() for p in m.parameters()] for k,m in model.named_children()}
    vals,grad,wall = do_update(model,opt,cache,ids,measure=True)
    post, after_repr = observe(model,probe,arm)
    metrics = {}
    for k,m in model.named_children():
        length = norm(params[k])
        diff = norm(p-old for p,old in zip(m.parameters(),params[k],strict=True))
        metrics[k] = dict(parameter_norm=length, gradient_norm=grad[k],relative_update=diff/max(length,1e-12))
    err = probe_target-post
    return vals,wall,dict(step=n,lr=lr(n),loss_HP2=vals[0],grad_norm=vals[1],G_mean_MSE=vals[2],
                         G_center_MSE=vals[3],G_pair_MSE=vals[4],N_MSE=vals[5],
                         parameters=metrics,residual_grad={k:v for k,v in grad.items() if ".residual." in k},
                         before_repr=before_repr,after_repr=after_repr,panel_rmse_HP=rms(err),
                         single_update_HP=rms(post-pre), cumulative_HP=rms(post-starting),
                         single_group_HP=rms(group_delta(post-pre)),cumulative_group_HP=rms(group_delta(post-starting)))


def continue_arm(arm, target, cache, probe, probe_target):
    latest = OUT/"latest"/f"{arm}.json"
    if latest.is_file():
        rec = read(latest)
        n = rec["updates"]
        if n>=target:
            return
        model,opt,sampler,curve,tapes,restore_s = restore(arm,cache,rec)
    else:
        model,pin = pilot_model(arm)
        assert pin==read(OUT/"training-freeze.json")["initial"][arm]
        model = model.cuda()
        n,opt,sampler,curve,tapes,restore_s = 0,adam(model,"B"),Sampler(cache),[],[],0.
        checkpoint(arm,0,model,opt,sampler,curve,tapes,cache)
    seed_model,_ = pilot_model(arm)
    starting = observe(seed_model.cuda(),probe,arm)[0]
    del seed_model
    while n<target and time()+8<cutoff("train_stop"):
        end = min(n+BLOCK,target)
        planned = np.stack([sampler.next() for _ in range(end-n)])
        block_id = dict(start=n+1,end=end,sha256=tensor_digest(planned),presentations=(end-n)*160)
        # Bounds depend on the frozen shared targets. A resume uses the same bounds.
        seal(OUT/"batches"/f"{n+1:06}-{end:06}.json",block_id)
        rows,deep = [],[]
        train_started = perf_counter()
        for step,ids in enumerate(planned,n+1):
            if time()+5>=cutoff("train_stop"):
                print(f"Training stop during unpublished block {arm} {n+1}–{end}",flush=True)
                save(OUT/"stopped.json",dict(arm=arm,committed=n,discarded_updates=step-1-n,block=block_id))
                return
            opt.param_groups[0]["lr"] = lr(step)
            if step in (1,2,65536,65537,65538,65600,66048) or step%512==0 or step==end:
                vals,wall,diag = measure_panel(model,opt,cache,arm,ids,step,probe,probe_target,starting)
                deep.append(diag)
            else:
                vals,_,wall = do_update(model,opt,cache,ids)
            rows.append((vals[0],vals[1],min(1.,10/(vals[1]+1e-6)),wall))
        actual = perf_counter()-train_started
        a = np.asarray(rows)
        n = end
        curve.append(dict(step=end,lr=lr(end),loss_HP2=stats(a[:,0]),normalized_loss=stats(a[:,0]/64),
                         preclip=stats(a[:,1]),clip_rate=float((a[:,2]<1).mean()),clip_multiplier=stats(a[:,2]),
                         update_s=stats(a[:,3]),block_s=actual,updates_per_s=len(a)/actual,
                         sample_C_per_s=160*len(a)/actual,restore_s=restore_s,diagnostics=deep))
        tapes.append(block_id)
        checkpoint(arm,n,model,opt,sampler,curve,tapes,cache)
        save(OUT/"curves"/f"{arm}.json",curve)
        restore_s = 0.
        if n in POINTS or n%8192==0:
            print(f"{datetime.now().astimezone().isoformat()} {arm} {n} {len(a)/actual:.2f} updates/s",flush=True)


def run(limit):
    settings()
    torch.cuda.manual_seed_all(SEED)
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")
    cache, facts = open_corpus()
    initialized(cache)
    if not (OUT/"corpus.json").exists():
        save(OUT/"corpus.json",facts)
    probe_ids = Sampler(cache,seed=SEED+1).next()
    probe,y = transfer(pack(cache,probe_ids),"cuda")
    seal(OUT/"probe.json",dict(seed=SEED+1,ids_sha256=tensor_digest(probe_ids),role="fixed in-distribution training probe"))
    for target in (n for n in POINTS if n and n<=limit):
        for arm in ARM_ORDER:
            if time()+8>=cutoff("train_stop"):
                return
            try:
                continue_arm(arm,target,cache,probe,y)
            except Exception as exc:
                save(OUT/"failures"/f"{arm}-{int(time())}.json",dict(arm=arm,target=target,error=repr(exc)))
                raise
        assert all(point(a,target).is_file() for a in ARM_ORDER)
        seal(OUT/"common"/f"{target:06}.json",dict(step=target,arms=list(ARM_ORDER),presentations_per_arm=160*target))
    if limit == POINTS[-1]:
        save(OUT/"training-end.json",dict(common=limit,when=datetime.now().astimezone().isoformat()))


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--through",type=int,choices=POINTS[1:],default=POINTS[-1])
    run(parser.parse_args().through)
