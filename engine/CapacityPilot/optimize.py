"""Matched short-run AdamW diagnostics, synchronized microbenchmarks and recovery."""
import hashlib
from time import perf_counter, time

import numpy as np
import torch

from capacity_paths import ASSET, OUT, RAW, cutoff, read, receipt, save, sha
from data import entity_stats, pack, transfer
from model import ARMS, MODULES, architecture, initialize, load_deploy
from sampling import Sampler, correctness, objective, same_root
from study_paths import OLD, SEED

CONFIG = {"A": (.00035, 1., 10.), "B": (.00035, 64., 10.), "C": (.0001, 64., 10.)}
MATRIX = [(arm, config) for config in CONFIG for arm in ("W40", "W256")]
MATRIX += [("W160", "B"), ("W160-DEPTH", "B")]
MARKS = {1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048}


def stats(values):
    a = np.asarray(values, np.float64)
    return dict(mean=float(a.mean()), p50=float(np.median(a)),
                p95=float(np.quantile(a, .95)), max=float(a.max()))


def sync(device):
    if device == "cuda":
        torch.cuda.synchronize()


def rms(x):
    return float(x.square().mean().sqrt())


def norm(values):
    return float(torch.linalg.vector_norm(torch.stack([v.detach().norm() for v in values])))


def group_delta(x):
    group = x[:64].reshape(16, 4)
    pairs = torch.triu_indices(4, 4, 1, device=x.device)
    return group[:, pairs[0]] - group[:, pairs[1]]


def tensor_digest(arr):
    return hashlib.sha256(np.asarray(arr, dtype="<i8").tobytes()).hexdigest()


def save_torch(name, obj):
    path = RAW / name
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".partial")
    torch.save(obj, tmp)
    tmp.replace(path)
    return receipt(path)


def verify_load(pin, device="cpu"):
    path = ASSET / pin["path"]
    if sha(path) != pin["sha256"]:
        raise ValueError(f"Checkpoint changed: {path}")
    return torch.load(path, map_location=device, weights_only=False)


def settings():
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.set_float32_matmul_precision("highest")
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.manual_seed(SEED)


def adam(model, config):
    return torch.optim.AdamW(model.parameters(), lr=CONFIG[config][0], weight_decay=.01)


def step(model, opt, cache, ids, device, config, *, timed=False, monitor=False, mixed=False):
    _, scale, clip = CONFIG[config]
    clock = {}
    st = perf_counter()
    mark = st

    def lap(name):
        nonlocal mark
        if timed:
            sync(device)
            now = perf_counter()
            clock[name] = (now-mark)*1000
            mark = now

    batch = pack(cache, ids)
    lap("pack_ms")
    args, target = transfer(batch, device)
    lap("transfer_ms")
    opt.zero_grad(set_to_none=True)
    with torch.autocast("cuda", enabled=mixed, dtype=torch.bfloat16):
        pred = model(*args)
    lap("forward_ms")
    raw = objective(pred.float(), target)[0]
    loss = raw / scale
    lap("loss_ms")
    loss.backward()
    lap("backward_ms")
    gradients = None
    if monitor:
        gradients = {name: norm(p.grad for p in module.parameters())
                     for name, module in model.named_children()}
        for name in MODULES:
            module = getattr(model, name)
            if len(module) == 4:
                for i in (0, 2):
                    gradients[f"{name}.residual.{i}"] = norm(p.grad for p in module[-1].branch[i].parameters())
    grad = torch.nn.utils.clip_grad_norm_(model.parameters(), clip, error_if_nonfinite=True)
    lap("clip_ms")
    opt.step()
    lap("adamw_ms")
    loss_hp2, preclip = torch.stack((raw.detach(), grad)).tolist()
    if not (np.isfinite(loss_hp2) and np.isfinite(preclip)):
        raise FloatingPointError((loss_hp2, preclip))
    clock["wall_ms"] = (perf_counter()-st)*1000
    return dict(loss_HP2=loss_hp2, preclip=preclip, clip_multiplier=min(1., clip/(preclip+1e-6)),
                gradients=gradients, **clock)


@torch.inference_mode()
def observe(model, panel, arm):
    rows = {}
    hooks = []
    width = ARMS[arm][0]
    if width != 40:
        for name in MODULES:
            module = getattr(model, name)
            def capture(_, args, out, label=name):
                rows[label] = dict(duplicate_representation_rms=rms(out[..., 40:] -
                    out[..., torch.arange(40, width, device=out.device) % 40]))
                if len(getattr(model, label)) == 4:
                    rows[label]["residual_rms"] = rms(out-args[0])
            hooks.append((module[-1] if len(module) == 4 else module).register_forward_hook(capture))
    try:
        return model(*panel), rows
    finally:
        for hook in hooks:
            hook.remove()


def microbatch_proof(model, cache, ids):
    args, target = pack(cache, ids)
    pred = model(*args)
    total = objective(pred, target)[0]
    params = tuple(model.parameters())
    full = torch.autograd.grad(total, params)
    table, indices, groups = args
    # Split both pools in half, retaining whole four-candidate G groups.
    pieces = []
    for start in (0, 32):
        positions = torch.cat((torch.arange(start, start+32), torch.arange(64+start//32*48, 112+start//32*48)))
        error = target[positions] - model(table, indices[positions], groups)
        loss = .2 * same_root(error[:32].reshape(8, 4))[0] + .3 * error[32:].square().mean()
        pieces.append(torch.autograd.grad(loss, params))
    errs = []
    for a, x, y in zip(full, *pieces, strict=True):
        torch.testing.assert_close(a, x+y, rtol=1e-8, atol=1e-8)
        errs.append(float((a-x-y).abs().max()))
    return dict(fp64_parameter_gradient_max_error=max(errs), proof=correctness())


def identities(arm, config, cache, step_count, role, device):
    return dict(arm=arm, config=config, role=role, updates=step_count, device=device,
                old_sha256=OLD, cache=cache.identity, precision="FP32-no-TF32")


def checkpoint(path, ident, model, opt, sampler):
    started = perf_counter()
    saved = save_torch(path,dict(identity=ident,weights=model.state_dict(),optimizer=opt.state_dict(),
        sampler=sampler.state(),cpu_rng=torch.get_rng_state(),
        cuda_rng=torch.cuda.get_rng_state() if ident["device"]=="cuda" else None))
    saved["save_ms"] = (perf_counter()-started)*1000
    return saved


def recover(pin, ident, cache):
    started = perf_counter()
    arm, config, device = (ident[k] for k in ("arm","config","device"))
    obj = verify_load(pin)
    if obj["identity"] != ident or ident["role"] != "CAPACITY-0-recovery" or ident["cache"] != cache.identity:
        raise ValueError("Recovery checkpoint identity mismatch")
    model = architecture(arm).to(device)
    model.load_state_dict(obj["weights"],strict=True)
    opt = adam(model,config)
    opt.load_state_dict(obj["optimizer"])
    sampler = Sampler(cache)
    sampler.restore(obj["sampler"])
    torch.set_rng_state(obj["cpu_rng"])
    if device == "cuda":
        torch.cuda.set_rng_state(obj["cuda_rng"])
    sync(device)
    return model,opt,sampler,(perf_counter()-started)*1000


def cold_replay(cache):
    result = {}
    for path in sorted((OUT/"optimization").glob("*.json")):
        if path.name.endswith(".failure.json"):
            continue
        meta = read(path)
        if not meta["recovery"] or not meta["recovery"].get("optimizer_replay"):
            continue
        arm, cfg, device, mixed, end = (meta[k] for k in ("arm","config","device","mixed","updates"))
        ident = identities(arm,cfg,cache,end-1,"CAPACITY-0-recovery",device)
        ident["mixed"] = mixed
        model,opt,sampler,load_ms = recover(meta["recovery"],ident,cache)
        ids = sampler.next()
        assert tensor_digest(ids) == meta["recovery"]["next_batch"]
        measured = step(model,opt,cache,ids,device,cfg,mixed=mixed)
        pin = meta["deployment"]
        reference,_ = load_deploy(ASSET/pin["path"],pin["sha256"])
        args,_ = transfer(pack(cache,Sampler(cache, seed=SEED+1).next()),"cpu")
        with torch.inference_mode():
            model = model.cpu()
            delta = rms(model(*args)-reference(*args))
            maximum = max(float((a-b).abs().max()) for a,b in zip(model.parameters(),reference.parameters(),strict=True))
        assert maximum <= .0001 and delta <= .001
        result[path.stem] = dict(load_ms=load_ms, replay_ms=measured["wall_ms"], rms_HP=delta,
                                max_parameter_error=maximum, next_batch=tensor_digest(ids))
        print("cold replay",path.stem,delta,flush=True)
    save(OUT/"cold-recovery.json",result)


def bench(cache, old, device, samples=36):
    sampler = Sampler(cache)
    batches = [sampler.next() for _ in range(samples+12)]
    output = {}
    for arm in ARMS:
        if time() >= cutoff("research_stop"):
            break
        model = initialize(old, arm)[0].to(device)
        opt = adam(model, "A")
        for ids in batches[:12]:
            step(model, opt, cache, ids, device, "A")
        if device == "cuda":
            torch.cuda.reset_peak_memory_stats()
        fast = [step(model, opt, cache, ids, device, "A") for ids in batches[12:]]
        phases = [step(model, opt, cache, ids, device, "A", timed=True) for ids in batches[12:]]
        timings = {key: stats([row[key] for row in phases]) for key in (
            "pack_ms", "transfer_ms", "forward_ms", "loss_ms", "backward_ms", "clip_ms", "adamw_ms", "wall_ms")}
        timings["normal_wall_ms"] = stats([row["wall_ms"] for row in fast])
        speed = 1000/timings["normal_wall_ms"]["mean"]
        output[arm] = dict(ms=timings, updates_per_s=speed, effective_C_per_s=160*speed,
                           peak_allocated_B=torch.cuda.max_memory_allocated() if device=="cuda" else None,
                           peak_reserved_B=torch.cuda.max_memory_reserved() if device=="cuda" else None)
        print("benchmark", device, arm, round(speed, 2), flush=True)
        del model, opt
        if device == "cuda":
            torch.cuda.empty_cache()
    result = dict(device=device, warmup=12, samples=samples, original_batch_stats=entity_stats(cache, batches[12:]),
                  batch_sha256=tensor_digest(batches), arms=output)
    save(OUT / f"benchmark-{device}.json", result)
    return result


def bf16_acceptance(cache, old):
    batches = [Sampler(cache,seed=SEED+i).next() for i in range(8)]
    model = initialize(old,"W256")[0].cuda()
    rows = []
    for ids in batches:
        args,y = transfer(pack(cache,ids),"cuda")
        checkpoints = []
        for mixed in (False,True):
            with torch.autocast("cuda", enabled=mixed, dtype=torch.bfloat16):
                pred = model(*args)
            loss = objective(pred.float(),y)[0]/64
            grad = torch.autograd.grad(loss, tuple(model.parameters()))
            checkpoints.append((pred.float(),float(loss.detach()),grad))
        fp, bf = checkpoints
        rows.append(dict(batch=tensor_digest(ids), pred_rms_HP=rms((fp[0]-bf[0]).detach()),
                         abs_normalized_loss_error=abs(fp[1]-bf[1]), fp32_loss=fp[1],
                         gradient_error_relative=norm(a-b for a,b in zip(fp[2],bf[2],strict=True))/norm(fp[2])))
    save(OUT/"bf16-probe.json",dict(arm="W256",optimizer="B",rows=rows))


def optimize(cache, old, device, dose, *, mixed=False):
    # Generate the reference sequence before any optimizer observes it.
    sampler = Sampler(cache)
    planned = np.stack([sampler.next() for _ in range(dose)])
    panel_ids = Sampler(cache, seed=SEED+1).next()
    panel, verify_y = transfer(pack(cache, panel_ids), device)
    plan_path = RAW/("bf16-batches.npz" if mixed else "batches.npz")
    pending = plan_path.with_suffix(".partial")
    with pending.open("wb") as stream:
        np.savez_compressed(stream, indices=planned, monitor=panel_ids)
    pending.replace(plan_path)
    save(OUT / ("bf16-plan.json" if mixed else "training-plan.json"),
         dict(dose=dose, batch_sha256=tensor_digest(planned), panel_sha256=tensor_digest(panel_ids),
              block_sha256=[tensor_digest(planned[i:i+128]) for i in range(0,dose,128)], seed=SEED,
              configs=CONFIG, matrix=[["W256","B"]] if mixed else MATRIX, raw=receipt(plan_path)))
    matrix = [("W256","B")] if mixed else MATRIX
    for arm, cfg in matrix:
        if time() >= cutoff("research_stop"):
            break
        tag = f"{arm}-{cfg}" + ("-BF16" if mixed else "")
        path = OUT / "optimization" / f"{tag}.json"
        if path.exists():
            continue
        model = initialize(old, arm)[0].to(device)
        opt = adam(model, cfg)
        sampler = Sampler(cache)
        init, _ = observe(model, panel, arm)
        previous = init
        end = dose
        curves, updates = [], []
        recovery = None
        stopped_recovery = None
        start = perf_counter()
        try:
            for count, expected in enumerate(planned, 1):
                if time() >= cutoff("train_stop"):
                    end = count - 1
                    break
                if count == end:
                    ident = identities(arm, cfg, cache, count-1, "CAPACITY-0-recovery", device)
                    ident["mixed"] = mixed
                    recovery = checkpoint(f"checkpoints/{tag}-recover.pt",ident,model,opt,sampler)
                ids = sampler.next()
                assert np.array_equal(ids, expected)
                deep = count in MARKS or count == end
                if deep:
                    before, repr_before = observe(model, panel, arm)
                    before_params = {k: [p.detach().clone() for p in m.parameters()]
                                     for k, m in model.named_children()}
                update = step(model, opt, cache, ids, device, cfg, monitor=deep, mixed=mixed)
                updates.append(update)
                if deep:
                    after, repr_after = observe(model, panel, arm)
                    change = {}
                    for name, module in model.named_children():
                        left = before_params[name]
                        delta_norm = norm(p-a for p, a in zip(module.parameters(), left, strict=True))
                        change[name] = dict(before_norm=norm(left), after_norm=norm(module.parameters()),
                                            delta_norm=delta_norm, relative=delta_norm/max(norm(left), 1e-12))
                    curves.append(dict(step=count, **update, modules=change, pre_repr=repr_before,
                        post_repr=repr_after, panel_rmse_HP=rms(after-verify_y),
                        single_update_HP=rms(after-before), cumulative_HP=rms(after-init),
                        between_marks_HP=rms(after-previous), single_group_delta_HP=rms(group_delta(after-before)),
                        cumulative_group_delta_HP=rms(group_delta(after-init))))
                    previous = after
            elapsed = perf_counter()-start
            if not updates:
                raise TimeoutError("No remaining updates before training stop")
            if end == dose:
                restored, opt2, replay, recovery["load_ms"] = recover(recovery,ident,cache)
                ids = replay.next()
                assert np.array_equal(ids, planned[-1])
                step(restored, opt2, cache, ids, device, cfg, mixed=mixed)
                differences = [float((a.detach()-b.detach()).abs().max())
                               for a, b in zip(model.parameters(), restored.parameters(), strict=True)]
                recovery.update(next_batch=tensor_digest(ids), replay_max_parameter_error=max(differences),
                                replay_panel_rms_HP=rms(observe(model,panel,arm)[0]-observe(restored,panel,arm)[0]))
                recovery["optimizer_replay"] = recovery["replay_panel_rms_HP"] <= .001
            else:
                ident = identities(arm,cfg,cache,end,"CAPACITY-0-recovery",device)
                ident["mixed"] = mixed
                stopped_recovery = checkpoint(f"checkpoints/{tag}-stopped.pt",ident,model,opt,sampler)
            ident = identities(arm, cfg, cache, end, "CAPACITY-0-score", device)
            ident["mixed"] = mixed
            ident["recovery_qualified"] = bool(recovery and recovery["optimizer_replay"])
            deployment = save_torch(f"checkpoints/{tag}-score.pt", dict(identity=ident, weights=model.state_dict()))
            deploy, recovered_id = load_deploy(ASSET/deployment["path"], deployment["sha256"])
            assert recovered_id == ident
            with torch.inference_mode():
                cpupanel, _ = transfer(pack(cache, panel_ids), "cpu")
                deployment["cpu_gpu_max_error_HP"] = float((deploy(*cpupanel)-observe(model,panel,arm)[0].cpu()).abs().max())
            gradients = [u["preclip"] for u in updates]
            result = dict(arm=arm, config=cfg, device=device, mixed=mixed, updates=end, seconds=elapsed,
                          batch_sha256=tensor_digest(planned[:end]), clip_rate=np.mean([u["clip_multiplier"]<1 for u in updates]).item(),
                          preclip=stats(gradients), original_HP_preclip=stats([g*CONFIG[cfg][1] for g in gradients]),
                          clip_multiplier=stats([u["clip_multiplier"] for u in updates]),
                          update_wall_ms=stats([u["wall_ms"] for u in updates]),
                          train_first_loss_HP2=stats([u["loss_HP2"] for u in updates[:min(64,end)]]),
                          train_last_loss_HP2=stats([u["loss_HP2"] for u in updates[-min(64,end):]]),
                          coverage=sampler.coverage(), curve=curves, recovery=recovery,
                          stopped_recovery=stopped_recovery, deployment=deployment)
            save(path, result)
            print(tag, end, round(elapsed, 1), "seconds clip", result["clip_rate"], flush=True)
            if end == dose and not recovery["optimizer_replay"]:
                raise ValueError(f"Optimizer replay exceeded .001 HP RMS: {recovery['replay_panel_rms_HP']}")
        except Exception as exc:
            failure = path.with_name(f"{path.stem}-{int(time())}.failure.json")
            save(failure,dict(completed=len(updates),error=repr(exc),curve=curves,recovery=recovery))
            raise
