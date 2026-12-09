"""Fit A2-H40-N from natural C labels on world-disjoint historical data."""
from argparse import ArgumentParser
from collections import defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import sys
from time import perf_counter

import numpy as np
import torch

from act2_adapt_job import POLICY, REPO, ROOT, TIERS, open_pin, output, pin, read, save, sha

SEED = 22122001
BATCH = 160
PERIOD = 256
CAP = 32768
PATIENCE = 5
MIN_DELTA = .025
LOSS_SCALE = 64.0
DEVICE = "cuda"


def checkpoint(path, **state):
    temp = path.with_suffix(".writing")
    torch.save(state, temp)
    temp.replace(path)
    return pin(path)


class Dataset:
    def __init__(self, index):
        # Concatenate local vocabularies while preserving a single padding row at index 0.
        shards = []
        for part in index["parts"]:
            with np.load(open_pin(part["tensors"])) as shard:
                meta = shard["meta"]
                assert np.array_equal(shard["loss"], meta[:, 4] - meta[:, 5])
                take = np.flatnonzero(meta[:, 3] >= 0)
                if take.size:
                    shards.append((meta[take], shard["table"], shard["values"], shard["ptr"], take))
        n = sum(len(s[0]) for s in shards)
        width = max(int((ptr[take+1]-ptr[take]).max()) for _, _, _, ptr, take in shards)
        tiled = np.zeros((n, width), dtype=np.int32)
        meta_parts, tables = [], [np.zeros((1, 16), dtype=np.float32)]
        token_offset, row_begin, fight_begin = 0, 0, 0
        for meta, table, tokens, ptr, take in shards:
            assert np.all(table[0] == 0)
            for i, j in enumerate(take, row_begin):
                row = tokens[ptr[j]:ptr[j+1]]
                assert row.min() > 0 and row.max() < len(table)
                tiled[i, :len(row)] = row + token_offset
            meta[:, 2] += fight_begin
            fight_begin = int(meta[:, 2].max()) + 1
            row_begin += len(meta)
            token_offset += len(table) - 1
            tables.append(table[1:])
            meta_parts.append(meta)
        self.meta = np.concatenate(meta_parts)
        self.width = (tiled != 0).sum(axis=1)
        self.tables = torch.as_tensor(np.concatenate(tables), device=DEVICE)
        self.rows = torch.as_tensor(tiled, device=DEVICE)
        self.target = torch.as_tensor(self.meta[:, 4]-self.meta[:, 5], dtype=torch.float32, device=DEVICE)
        self.pools = {}
        self.weights = np.zeros(n, dtype=np.float64)
        for split in (0, 1):
            for tier in range(len(TIERS)):
                rows = np.flatnonzero((self.meta[:, 1] == split) & (self.meta[:, 3] == tier))
                fights = defaultdict(lambda: defaultdict(list))
                for i in rows:
                    seed, _, fight, *_ = self.meta[i]
                    fights[int(seed)][int(fight)].append(i)
                assert rows.size and fights
                self.pools[split, tier] = [[np.asarray(f) for f in fs.values()] for fs in fights.values()]
                for fs in fights.values():
                    for ids in fs.values():
                        self.weights[ids] = 1/(len(fights)*len(fs)*len(ids))
        self.seen = np.zeros(n, dtype=np.int32)

    def batch(self, indices):
        gpu = torch.as_tensor(indices, device=DEVICE)
        groups = int(self.meta[indices, 6].max())
        width = int(self.width[indices].max())
        return (self.tables, self.rows[gpu, :width], groups), self.target[gpu]

    def take(self, rng):
        rows = []
        for tier in range(len(TIERS)):
            worlds = self.pools[0, tier]
            for w in rng.choice(len(worlds), BATCH//len(TIERS), replace=len(worlds) < BATCH//len(TIERS)):
                fs = worlds[w]
                fight = fs[rng.integers(len(fs))]
                rows.append(int(rng.choice(fight)))
        np.add.at(self.seen, rows, 1)
        return np.asarray(rows)


def stats(values, truth, weights):
    e = values - truth
    return dict(C=len(e), MAE=float(np.average(np.abs(e), weights=weights)),
                MSE=float(np.average(e**2, weights=weights)), bias=float(np.average(e, weights=weights)))


@torch.inference_mode()
def predict(model, data, indices):
    loss = []
    for part in range(0, len(indices), 512):
        ids = indices[part:part+512]
        args, _ = data.batch(ids)
        loss.append(model(*args).cpu().numpy())
    return data.meta[indices, 4] - np.concatenate(loss).astype(np.float64)


def evaluate(model, data, ids, values=None):
    pred = predict(model, data, ids) if values is None else values
    tier = data.meta[ids, 3]
    truth = data.meta[ids, 5]
    result = {}
    for j, name in enumerate(TIERS):
        take = tier == j
        weights = data.weights[ids[take]]
        result[name] = stats(pred[take], truth[take], weights)
        result[name]["RMSE"] = result[name]["MSE"]**.5
        death = take & (truth == 0)
        result[name]["death_prediction"] = float(np.average(pred[death], weights=data.weights[ids[death]]))
        result[name]["death_C"] = int(death.sum())
    result["balanced_RMSE"] = (sum(result[k]["MSE"] for k in TIERS)/len(TIERS))**.5
    result["balanced_MAE"] = sum(result[k]["MAE"] for k in TIERS)/len(TIERS)
    return result


def calibration(data, train, pred):
    result = {}
    for j, name in enumerate(TIERS):
        mask = data.meta[train, 3] == j
        x, y, w = pred[mask], data.meta[train[mask], 5], data.weights[train[mask]]
        mx, my = np.average(x, weights=w), np.average(y, weights=w)
        slope = np.average((x-mx)*(y-my), weights=w) / np.average((x-mx)**2, weights=w)
        a = max(float(slope), .001)
        result[name] = dict(a=a, b=float(my-a*mx), unconstrained=float(slope))
    return result


def calibrate(data, dev, values, coefficients):
    result = values.copy()
    for j, name in enumerate(TIERS):
        take = data.meta[dev, 3] == j
        p = coefficients[name]
        result[take] = p["a"]*values[take]+p["b"]
    return result


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("inventory")
    parser.add_argument("--updates", type=int, default=CAP)
    cli = parser.parse_args()
    assert 0 < cli.updates <= CAP and cli.updates % PERIOD == 0
    assert torch.cuda.is_available(), "Frozen FP32 CUDA training requires CUDA"
    torch.set_num_threads(1)
    torch.set_float32_matmul_precision("highest")
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    begin = perf_counter()
    source = ROOT / cli.inventory / "result.json"
    index = read(source)
    plan = read(open_pin(index["plan"]))
    assert plan["production"] and plan["policy"] == sha(POLICY)
    initial = read(POLICY)["b40"]
    assert initial == plan["initial"]
    lock = dict(inventory=pin(source), initialization=initial, seed=SEED, batch=BATCH, fp32=True, TF32=False,
                loss_scale=LOSS_SCALE, optimizer="AdamW", lr=.00035, decay=.01, clip=10, max_updates=cli.updates,
                report_every=PERIOD, patience=PATIENCE, minimum_improvement=MIN_DELTA,
                select="lowest unrounded equally weighted Elite/Boss source/fight/C RMSE on historical dev",
                sampling="80 Elite and 80 Boss; uniformly choose source, then fight, then C within fight",
                calibration="train-only positive affine by room, no deployment", architecture="B40 unchanged")
    save(output() / "plan.json", lock)
    data = Dataset(index)
    read_s = perf_counter()-begin
    train, dev = [np.flatnonzero(data.meta[:, 1] == i) for i in range(2)]
    spec = spec_from_file_location("rep12_value", REPO / "engine/CombatValue/train.py")
    architecture = module_from_spec(spec)
    sys.path.insert(0, str(REPO / "engine/CombatValue"))
    spec.loader.exec_module(architecture)
    model = architecture.Value(40).to(DEVICE)
    old = torch.load(open_pin(initial), map_location="cpu", weights_only=True)
    assert old["identity"]["arm"] == "B40" and old["identity"]["updates"] == 98304
    model.load_state_dict(old["weights"], strict=True)
    opt = torch.optim.AdamW(model.parameters(), lr=.00035, weight_decay=.01)
    old_dev = predict(model, data, dev)
    old_train = predict(model, data, train)
    coeff = calibration(data, train, old_train)
    cal_dev = calibrate(data, dev, old_dev, coeff)
    old_metrics = evaluate(model, data, dev, old_dev)
    cal_metrics = evaluate(model, data, dev, cal_dev)
    save(output() / "calibration.json", dict(coefficients=coeff, old=old_metrics, calibrated=cal_metrics))
    print(f"Cold L1 tensor load {read_s:.2f}s; train C {len(train)}, dev C {len(dev)}; old RMSE {old_metrics['balanced_RMSE']:.4f}")
    curves = [dict(step=0, dev=old_metrics)]
    t0 = perf_counter()
    best, improved, stale = None, float("inf"), 0
    opt_record = None
    for step in range(1, cli.updates+1):
        batch = data.take(rng)
        args, target = data.batch(batch)
        opt.zero_grad(set_to_none=True)
        loss = (model(*args)-target).square().mean()/LOSS_SCALE
        loss.backward()
        grad = torch.nn.utils.clip_grad_norm_(model.parameters(), 10, error_if_nonfinite=True)
        opt.step()
        if opt_record is None:
            opt_record = torch.zeros(4, dtype=torch.float64, device=DEVICE)
        opt_record += torch.stack((loss.detach(), grad.detach(), (grad > 10).float(), grad.detach().square()))
        if step % PERIOD:
            continue
        mean_loss, mean_grad, clip_rate, grad2 = (opt_record / PERIOD).tolist()
        opt_record = None
        dev_metrics = evaluate(model, data, dev)
        metric = dev_metrics["balanced_RMSE"]
        row = dict(step=step, dev=dev_metrics, scaled_loss=mean_loss, grad_mean=mean_grad, clip_rate=clip_rate,
                   grad_rms=grad2**.5, wave_s=perf_counter()-t0, presentations=int(data.seen.sum()),
                   unique=int(np.count_nonzero(data.seen)))
        assert np.isfinite([mean_loss, mean_grad, metric]).all()
        curves.append(row)
        identity = dict(model="A2-H40-N", step=step, initial=initial, plan=sha(output() / "plan.json"))
        weights = {k: v.detach().cpu() for k, v in model.state_dict().items()}
        latest = checkpoint(output() / f"score-{step:05}.pt", identity=identity, weights=weights)
        recovery = checkpoint(output() / "latest-recovery.pt", identity=identity, optimizer=opt.state_dict(),
                              numpy=rng.bit_generator.state, cpu_rng=torch.get_rng_state(), cuda_rng=torch.cuda.get_rng_state(),
                              exposure=torch.from_numpy(data.seen), weights=weights)
        if best is None or metric < best["dev"]["balanced_RMSE"]:
            best = dict(file=latest, step=step, dev=dev_metrics)
            np.savez_compressed(output() / "dev-predictions.npz", id=data.meta[dev], weight=data.weights[dev],
                                old=old_dev, calibrated=cal_dev, adapt=predict(model, data, dev))
        if metric <= improved-MIN_DELTA:
            improved, stale = metric, 0
        else:
            stale += 1
        save(output() / "curve.json", dict(curve=curves, best=best, latest=latest, recovery=recovery))
        print(f"{step}: dev RMSE {metric:.4f}, Best {best['step']}, grad {mean_grad:.3f}, clipped {clip_rate:.1%}", flush=True)
        if stale == PATIENCE:
            break
        t0 = perf_counter()
    dataset = {str(split): {tier: dict(seeds=len(data.pools[split, j]), fights=sum(map(len, data.pools[split, j])),
                                       C=sum(len(c) for f in data.pools[split, j] for c in f))
                            for j, tier in enumerate(TIERS)} for split in (0, 1)}
    save(output() / "result.json", dict(best=best, latest=latest, recovery=recovery, calibration=pin(output()/"calibration.json"),
         curve=pin(output()/"curve.json"), predictions=pin(output()/"dev-predictions.npz"), early_stop=stale==PATIENCE,
         inventory=dataset, L1_cold_s=read_s, wall_s=perf_counter()-begin, steps=step, device=torch.cuda.get_device_name()))


if __name__ == "__main__":
    main()
