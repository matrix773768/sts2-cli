"""Exact TEMP-2B sampling, with independent training and CPU deployment receipts."""
from argparse import ArgumentParser
from copy import deepcopy
import hashlib
import math
from time import perf_counter, time

import numpy as np
import torch

from night_paths import (
    BASE, CONTRACT, EXTENDED, MATCHED, RAW, START, T1_SHA, arm_directory,
    cutoff, historical, read, save, seal, sha,
)
from checkpoints_v2 import initial
from encode_corpus import Cache
from sampling import Sampler, correctness, same_root
from train_value import load_point, optimizer, settings
from value_v2 import TemporalValue

ARMS = {"N1": ("T0", False), "N2": ("T0", True), "B": ("B", False), "T1": ("T1", False)}
PARAMETERS = {"T0": 227306, "T1": 247266, "B": 154673}
PAIR_POSITIONS = ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))
ROLES = {"train": "TEMP-2C-optimizer-recovery", "deploy": "TEMP-2C-CPU-score"}


def parent():
    return read(historical.OUT / "points/32768.json")


def model_for(architecture):
    if architecture == "T1":
        pin = read(historical.V2 / "acceptance.json")["model"]["checkpoint"]["T1"]
        assert pin["sha256"] == T1_SHA
        obj = torch.load(historical.pinned(pin), map_location="cpu", weights_only=True)
        model = TemporalValue.restore(obj, historical.OLD)
        for name, value in initial().state_dict().items():
            assert torch.equal(value, model.state_dict()[name]), name
    else:
        model = initial()
        if architecture == "B":
            model = model.base
    assert sum(p.numel() for p in model.parameters()) == PARAMETERS[architecture]
    return model


def forward(model, batch, architecture, diagnostics=False):
    if architecture == "B":
        return model(batch.table, batch.indices, batch.groups)
    return model(batch, diagnostics=diagnostics)


def losses(error, weighted, mixed=False):
    group_error = error[:64].reshape(16, 4)
    hard_end = 120 if mixed else 160
    n = error[64:hard_end].square().mean()
    group, mean, centered = same_root(group_error)
    nearest = (group_error[:, 0] - group_error[:, 1]).square().mean()
    if weighted:
        all_pairs = 16 * centered.square().mean()
        group = mean.square().mean() + 3 / 16 * (0.6 * all_pairs + 2.4 * nearest)
    ordinary = error[120:].square().mean() if mixed else None
    total = .4 * group + (.35 if mixed else .6) * n
    if mixed:
        total = total + .25 * ordinary
    return total, group_error, mean, centered, n, nearest, ordinary, group


def prove_loss():
    x = torch.randn((16, 4), generator=torch.Generator().manual_seed(4), dtype=torch.float64)
    n = torch.linspace(-2, 2, 96, dtype=x.dtype)
    x.requires_grad_()
    values = losses(torch.cat((x.flatten(), n)), True)
    explicit = sum((3.0 if (i, j) == (0, 1) else 0.6) *
                   (x[:, i] - x[:, j]).square().mean() for i, j in PAIR_POSITIONS)
    expected = x.mean(1).square().mean() + 3 / 16 * explicit
    torch.testing.assert_close(values[-1], expected)
    torch.testing.assert_close(torch.autograd.grad(values[-1], x)[0], torch.autograd.grad(expected, x)[0])
    moved = losses(torch.cat(((x + 123).flatten(), n)), True)
    torch.testing.assert_close(values[-1] - values[2].square().mean(), moved[-1] - moved[2].square().mean())
    return dict(historical=correctness(), weights=[3., .6, .6, .6, .6, .6],
                pair_indices=[list(p) for p in PAIR_POSITIONS], numeric=True, gradient=True, translation=True)


def identities(arm, family, weighted, marks, cache):
    source = (parent()["training"]["sha256"] if arm in ("N1", "N2") else
              T1_SHA if arm == "T1" else historical.OLD)
    docs = historical.OUT
    return dict(stage=arm, base=BASE, architecture=family, parameters=PARAMETERS[family],
                source=source, schema=historical.SCHEMA, architecture_version=historical.ARCH,
                cache=cache.identity, panel=sha(docs / "panel-freeze.json"),
                dev=sha(docs / "new-dev-index.json"), historical_contract=sha(docs / "training-freeze.json"),
                contract=sha(CONTRACT), seed=historical.SEED, checkpoints=list(marks),
                batch=160, group_pairs=list(PAIR_POSITIONS), pair_weight=[3., .6, .6, .6, .6, .6] if weighted else [1.] * 6,
                sampling="TEMP-2B four ordered without-replacement pools", adamw=[.00035, .01], clip_norm=10.,
                float32=True, amp=False, tf32=False)


def identity(arm, step, role):
    assert role in ROLES
    return dict(arm=arm, step=step, role=ROLES[role], frozen=sha(arm_directory(arm) / "freeze.json"))


def write_tensor(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".partial")
    torch.save(payload, temp)
    temp.replace(path)
    return dict(path=path.relative_to(RAW).as_posix(), sha256=sha(path), bytes=path.stat().st_size)


def save_step(arm, model, opt, sampler, step, curve, tapes, pending, totals):
    dest = RAW / "value" / arm
    weights = {k: t.detach().cpu() for k, t in model.state_dict().items()}
    job = dict(identity=identity(arm, step, "train"), weights=weights, optimizer=opt.state_dict(),
               sampler=sampler.state(), cpu_rng=torch.get_rng_state(), gpu_rng=torch.cuda.get_rng_state(),
               curve=curve, sample_blocks=tapes, pending=pending, totals=totals)
    score = dict(identity=identity(arm, step, "deploy"), weights=weights)
    train = write_tensor(dest / f"train-{step:05}.pt", job)
    deploy = write_tensor(dest / f"deploy-{step:05}.pt", score)
    info = dict(arm=arm, step=step, training=train, deployment=deploy, coverage=sampler.coverage(),
                sample_blocks=tapes, elapsed=totals["wall"])
    save(arm_directory(arm) / "points" / f"{step:05}.json", info)
    return info


def restore(arm, receipt, role, device):
    pin = receipt["training" if role == "train" else "deployment"]
    p = RAW / pin["path"]
    assert sha(p) == pin["sha256"]
    obj = torch.load(p, map_location=device, weights_only=role == "deploy")
    assert obj["identity"] == identity(arm, receipt["step"], role)
    assert all(t.dtype == torch.float32 and torch.isfinite(t).all() for t in obj["weights"].values())
    return obj


def deploy(arm, receipt):
    family = read(arm_directory(arm) / "freeze.json")["architecture"]
    model = model_for(family)
    model.load_state_dict(restore(arm, receipt, "deploy", "cpu")["weights"], strict=True)
    return model.eval(), family


def monitor(model, details, family, weights, parameters, gradients, before):
    loss, group, mean, centered, n, nearest, ordinary, g_loss = details
    rest = (16 * centered.square().mean() - nearest) / 5
    metrics = dict(loss=float(loss.detach()), G_mse=float(group.square().mean()),
                   G_mean_mse=float(mean.square().mean()), G_centered_mse=float(centered.square().mean()),
                   G_pair_mse=float(centered.square().mean()) * 8 / 3,
                   near_pair_mse=float(nearest), other_pair_mse=float(rest), N_mse=float(n),
                   elite_G_mse=float(group[:8].square().mean()), boss_G_mse=float(group[8:].square().mean()),
                   weighted_near_contribution=float(3 / 16 * weights[0] * nearest),
                   weighted_other_contribution=float(15 / 16 * weights[1] * rest))
    if ordinary is not None:
        metrics["ordinary_MSE"] = float(ordinary)
    if before is not None:
        after = torch.cat([p.flatten() for p in parameters])
        metrics.update(parameter_l2=float(after.norm()), optimizer_update_l2=float((after - before).norm()))
    if gradients is not None:
        metrics.update(gradients)
    return metrics


def diagnostics(model, diag, details, params, architecture, deep):
    if diag is None:
        result = {}
    else:
        delta = diag["delta"].detach()
        result = dict(delta_rms=float(delta.square().mean().sqrt()))
        if architecture == "T1":
            with torch.no_grad():
                history = diag["history"].reshape(-1, 4, 40)
                r = model.recurrence_read(diag["history"])[:, None]
                h = model.read(diag["read_input"])
                effect = (model.delta(torch.nn.functional.silu(h+r) -
                                      torch.nn.functional.silu(h)).squeeze(-1) * diag["alive"]).sum(1)
                result.update(history_rms=history.square().mean((0, 2)).sqrt().tolist(),
                              update_rms=history.diff(dim=1).square().mean((0, 2)).sqrt().tolist(),
                              recurrence_projection_l2=float(model.recurrence_read.weight.norm()),
                              recurrence_HP_rms=float(effect.square().mean().sqrt()))
    if deep:
        _, _, mean, centered, n, nearest, ordinary, g = details
        vectors = []
        for value in (mean.square().mean()*.4, .4*(g-mean.square().mean()), n*(.6 if ordinary is None else .35)):
            raw = torch.autograd.grad(value, params, retain_graph=True, allow_unused=True)
            vectors.append(torch.cat([(torch.zeros_like(p) if v is None else v).flatten() for p, v in zip(params, raw)]))
        v = torch.stack(vectors)
        norm = v.norm(dim=1)
        normalized = v / norm.clamp_min(1e-30)[:, None]
        result.update(component_gradient_norm=norm.tolist(), component_gradient_cosine=(normalized @ normalized.T).tolist())
    return result


def update(model, opt, batch, target, architecture, weighted, measured, deep=False, mixed=False):
    params = list(model.parameters())
    opt.zero_grad(set_to_none=True)
    transferred = forward(model, batch, architecture, measured)
    pred, diag = transferred if measured and architecture != "B" else (transferred, None)
    terms = losses(target-pred, weighted, mixed)
    d = None
    before = None
    if measured:
        if diag is not None:
            diag["alive"] = batch.alive
        d = diagnostics(model, diag, terms, params, architecture, deep)
        if deep:
            before = torch.cat([p.detach().flatten() for p in params])
    terms[0].backward()
    if measured and architecture == "T1":
        with torch.no_grad():
            for name, layer in (("initialize", model.initialize), ("update", model.update), ("projection", model.recurrence_read)):
                d[name+"_gradient_l2"] = float(torch.stack([p.grad.norm() for p in layer.parameters()]).norm())
    gradient = torch.nn.utils.clip_grad_norm_(params, 10., error_if_nonfinite=True)
    opt.step()
    if not math.isfinite(float(terms[0].detach())):
        raise ValueError("Non-finite optimizer update")
    row = None
    if measured:
        with torch.no_grad():
            row = monitor(model, terms, architecture, [3.,.6] if weighted else [1.,1.], params, d, before)
            row["gradient_l2"] = float(gradient)
    return gradient, row


def prepare(arm, cache, architecture, weighted, marks):
    directory = arm_directory(arm)
    seal(directory / "freeze.json", identities(arm, architecture, weighted, marks, cache))
    sampler = Sampler(cache)
    model = model_for(architecture).cuda().train()
    opt = optimizer(model)
    points = sorted((directory / "points").glob("*.json"))
    if points:
        receipt = read(points[-1])
        obj = restore(arm, receipt, "train", "cuda")
        model.load_state_dict(obj["weights"], strict=True)
        opt.load_state_dict(obj["optimizer"])
        sampler.restore(obj["sampler"])
        torch.set_rng_state(obj["cpu_rng"].cpu())
        torch.cuda.set_rng_state(obj["gpu_rng"].cpu())
        return model, opt, sampler, receipt["step"], obj["curve"], obj["sample_blocks"], obj["pending"], obj["totals"]
    step = START if arm in ("N1", "N2") else 0
    if step:
        load_point(cache, "cuda", model, opt, sampler, parent())
        assert {int(x["step"]) for x in opt.state.values()} == {START}
    return model, opt, sampler, step, [], [], [], dict(wall=0., clipped=0, updates=0)


def preflight(arm, model, sampler, cache, architecture, weighted, step):
    directory = arm_directory(arm)
    if (directory / "preflight.json").exists():
        return
    accepted = prove_loss()
    temporary = deepcopy(model)
    quick = optimizer(temporary)
    probe = deepcopy(sampler.state())
    started = perf_counter()
    for i in range(8):
        b, y = cache.batch(sampler.next(), "cuda")
        _, row = update(temporary, quick, b, y, architecture, weighted, i == 7, i == 7)
    sampler.restore(deepcopy(probe))
    cpu = deepcopy(temporary).cpu().eval()
    b, y = cache.batch(sampler.next())
    with torch.inference_mode():
        assert torch.isfinite(forward(cpu, b, architecture)).all()
    sampler.restore(probe)
    if architecture == "T1":
        assert all(row[k] > 0 for k in ("initialize_gradient_l2", "update_gradient_l2", "recurrence_projection_l2"))
    seal(directory / "preflight.json", dict(step=step, temporary=8, wall=perf_counter()-started,
                checks=accepted, metrics=row, native_candidate_deploy_is_separate=True))


def learn(arm, cache):
    architecture, weighted = ARMS[arm]
    marks = EXTENDED if arm in ("N1", "N2") else MATCHED
    directory = arm_directory(arm)
    if (directory / "end.json").exists() and read(directory / "end.json")["step"] == marks[-1]:
        return
    torch.set_num_threads(1)
    model, opt, sampler, step, curve, tapes, pending, totals = prepare(arm, cache, architecture, weighted, marks)
    preflight(arm, model, sampler, cache, architecture, weighted, step)
    if step == 0 and not (directory / "points/00000.json").exists():
        save_step(arm, model, opt, sampler, step, curve, tapes, pending, totals)
    start = perf_counter()
    prior = totals["wall"]
    block_clipped = torch.zeros((), dtype=torch.int32, device="cuda")
    while step < marks[-1] and time()+40 < cutoff("value_safe"):
        ids = sampler.next()
        pending.append(ids.astype("<i4", copy=False))
        step += 1
        b, y = cache.batch(ids, "cuda")
        gradient, row = update(model, opt, b, y, architecture, weighted,
                               step % 64 == 0, step % 1024 == 0)
        block_clipped.add_(gradient > 10)
        totals["updates"] += 1
        if step % 512 == 0:
            digest = hashlib.sha256(np.stack(pending).tobytes()).hexdigest()
            tapes.append(dict(end=step, batches=len(pending), sha256=digest))
            pending = []
        if row is not None:
            totals["clipped"] += int(block_clipped)
            block_clipped.zero_()
            totals["wall"] = prior + perf_counter() - start
            row.update(step=step, **totals)
            curve.append(row)
        if step in marks:
            receipt = save_step(arm, model, opt, sampler, step, curve, tapes, pending, totals)
            cpu, _ = deploy(arm, receipt)
            with torch.inference_mode():
                assert torch.isfinite(forward(cpu, cache.batch(ids)[0], architecture)).all()
        if step % 512 == 0:
            save(directory / "live.json", dict(step=step, **totals))
            print(arm, step, round(totals["updates"]/totals["wall"], 2), "updates/s", flush=True)
    totals["clipped"] += int(block_clipped)
    totals["wall"] = prior + perf_counter() - start
    if step not in marks:
        save_step(arm, model, opt, sampler, step, curve, tapes, pending, totals)
    save(directory / "end.json", dict(arm=arm, step=step, target=marks[-1], curve=curve, **totals))


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("arms", choices=ARMS, nargs="+")
    arms = parser.parse_args().arms
    settings()
    cache = Cache()
    for name in arms:
        learn(name, cache)
