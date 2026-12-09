"""Train the three scalar objectives with one draw order and shared stop rule."""
from argparse import ArgumentParser
from math import isfinite
import os
from time import perf_counter

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
import numpy as np
import torch

from rank_job import ROOT, open_pin, output, pin, read, save
from rank_model import ARMS, CONDITIONS, PAIRS, SCHEMA, Panel, initialized, loss

CONFIG = dict(seed=232300, batch=64, learning_rate=.00035, weight_decay=.01, clip=2.,
              max_steps=16384, evaluate_every=256, min_steps=1024, patience=5,
              improvement_hp=.10, reduction_gate_hp=.50, device="cuda", tf32=False)


def read_panel(run, device):
    entry = ROOT/run/"result.json"
    ref = read(entry)
    assert ref["schema"] == SCHEMA
    return ref["role"], Panel(open_pin(ref["panel"]), device), pin(entry)


@torch.inference_mode()
def full_scores(model, data):
    order = torch.arange(len(data), device=data.bxl.device)
    return torch.cat([data.predict(model, part) for part in order.split(64)])


@torch.inference_mode()
def development(model, data):
    score = full_scores(model, data)
    choices = score.argmax(-1)
    old_choice = data.bxl[:, None].expand(-1, len(CONDITIONS))
    ties = score.gather(-1, old_choice[..., None]).squeeze(-1) == score.max(-1).values
    choices = torch.where(ties, old_choice, choices)
    picked = data.target.gather(-1, choices[:, None, :, None].expand(-1, data.target.shape[1], -1, 1))[..., 0]
    base = data.target.gather(-1, data.bxl[:, None, None, None].expand(-1, data.target.shape[1], 3, 1))[..., 0]
    means = (picked-base).mean(0)
    truth = data.target.mean(1)
    change = score[..., PAIRS[0]] - score[..., PAIRS[1]]
    delta = truth[..., PAIRS[0]] - truth[..., PAIRS[1]]
    fold_delta = data.target[..., PAIRS[0]]-data.target[..., PAIRS[1]]
    stable = ((fold_delta > 1).all(1) | (fold_delta < -1).all(1))
    direction = float(((change.sign() == delta.sign()) & stable).sum()/stable.sum().clamp_min(1))
    return dict(gain=float(means[:, 2].mean()), folds=means[:, 2].tolist(),
                conditions=dict(zip(CONDITIONS, means.mean(0).tolist(), strict=True)),
                absolute_rmse=float((score-truth).square().mean().sqrt()),
                direction=direction, direction_pairs=int(stable.sum()),
                delta_rmse=float((change-delta).square().mean().sqrt()),
                change_rate=float((choices[:, 2] != data.bxl).float().mean()))


def checkpoint(dirpath, step, model, optim, state):
    dest = dirpath/f"step-{step:05d}.pt"
    torch.save(dict(step=step, state=model.state_dict(), optimizer=optim.state_dict(), sampler=state,
                    config=CONFIG, schema=SCHEMA), dest)
    return pin(dest)


def setup():
    assert torch.cuda.is_available()
    torch.set_num_threads(1)
    torch.set_float32_matmul_precision("highest")
    torch.use_deterministic_algorithms(True)
    models, origin = initialized(CONFIG["seed"])
    for model in models.values():
        model.cuda()
    optim = {key: torch.optim.AdamW(net.parameters(), lr=CONFIG["learning_rate"], foreach=True,
                                   weight_decay=CONFIG["weight_decay"]) for key, net in models.items()}
    return models, optim, origin


def train_step(arm, model, optim, data, batch, target):
    optim.zero_grad(set_to_none=True)
    value = loss(arm, data.predict(model, batch), target)
    value.backward()
    gradient = torch.nn.utils.clip_grad_norm_(model.parameters(), CONFIG["clip"], foreach=True)
    optim.step()
    return value.detach(), gradient.detach()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("train")
    parser.add_argument("dev", nargs="?")
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    start = perf_counter()
    models, optimizers, origin = setup()
    device = CONFIG["device"]
    role, train, train_ref = read_panel(args.train, device)
    gpu = torch.cuda.get_device_name()
    rng = np.random.default_rng(CONFIG["seed"])
    if args.probe:
        assert role == "pilot" and not args.dev
        selected = torch.as_tensor(rng.integers(len(train), size=CONFIG["batch"]), device=device)
        target = train.target[selected].mean(1)
        vals = {}
        for arm in ARMS:
            val, grad = train_step(arm, models[arm], optimizers[arm], train, selected, target)
            vals[arm] = dict(loss=float(val), gradient_before_clip=float(grad))
            assert isfinite(float(val)) and 0 < float(grad) < 1000, (arm, val, grad)
        save(output()/"result.json", dict(passed=True, panel=train_ref, schema=SCHEMA, gpu=gpu, config=CONFIG,
             initialization=origin, measured=vals, peak_gpu_bytes=torch.cuda.max_memory_allocated(), seconds=perf_counter()-start))
        print("GPU backward", vals, flush=True)
        return
    assert role == "train" and len(train) >= 400 and args.dev
    role, dev, dev_ref = read_panel(args.dev, device)
    assert role == "dev" and len(dev) >= 56
    dest = output()
    latest, best, curve = {}, {}, []
    paths = {arm: dest/arm for arm in ARMS}
    for path in paths.values():
        path.mkdir()
    save(dest/"config.json", dict(config=CONFIG, train=train_ref, dev=dev_ref, initialization=origin, gpu=gpu))
    last_progress = 0
    watermark = {arm: float("-inf") for arm in ARMS}
    early_stop = "joint update cap"
    train_total = {arm: torch.zeros(2, device=device) for arm in ARMS}
    for step in range(CONFIG["max_steps"]+1):
        if step:
            idx = torch.as_tensor(rng.integers(len(train), size=CONFIG["batch"]), device=device)
            target = train.target[idx].mean(1)
            for arm in ARMS:
                value, grad = train_step(arm, models[arm], optimizers[arm], train, idx, target)
                train_total[arm] += torch.stack((value, grad))
        if step % CONFIG["evaluate_every"]:
            continue
        row = dict(step=step, arms={}, seconds=perf_counter()-start)
        for arm, model in models.items():
            values = development(model, dev)
            train_loss, train_grad = (train_total[arm]/CONFIG["evaluate_every"]).tolist()
            assert all(map(isfinite, (train_loss, train_grad, values["gain"])))
            train_total[arm].zero_()
            latest[arm] = checkpoint(paths[arm], step, model, optimizers[arm], rng.bit_generator.state)
            row["arms"][arm] = dict(**values, train_loss=train_loss, train_gradient=train_grad,
                                      checkpoint=latest[arm])
            if arm not in best or values["gain"] > best[arm]["gain"]:
                best[arm] = dict(**values, checkpoint=latest[arm], step=step)
        curve.append(row)
        save(dest/"curve.json", curve)
        for arm in ARMS:
            if best[arm]["gain"] >= watermark[arm] + CONFIG["improvement_hp"]:
                last_progress, watermark[arm] = step, best[arm]["gain"]
        print(step, {a: round(row["arms"][a]["gain"], 4) for a in ARMS}, "wall", round(row["seconds"], 1), flush=True)
        if step >= CONFIG["min_steps"] and step-last_progress >= CONFIG["patience"]*CONFIG["evaluate_every"]:
            early_stop = "joint development M-gain plateau"
            break
    eligible = [arm for arm in ARMS if best[arm]["gain"] >= CONFIG["reduction_gate_hp"] and min(best[arm]["folds"]) > 0]

    def rank(arm):
        return best[arm]["gain"], -best[arm]["step"]

    leader = max(ARMS, key=rank)
    selected = max(eligible, key=rank) if eligible else None
    save(dest/"result.json", dict(schema=SCHEMA, gpu=gpu, initialization=origin, config=CONFIG, train=train_ref,
         dev=dev_ref, step=step, stop=early_stop, curve=pin(dest/"curve.json"), latest=latest, best=best,
         development_leader=leader, deployment_eligible=eligible, deployment_evidence_gate=bool(eligible),
         deployment_representative=dict(arm=selected, **best[selected]) if selected is not None else None,
         peak_gpu_bytes=torch.cuda.max_memory_allocated(), wall_s=perf_counter()-start))


if __name__ == "__main__":
    main()
