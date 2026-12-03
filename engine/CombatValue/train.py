"""Common-start scalar MC regression and world-disjoint prediction ledgers."""

import argparse, collections, hashlib, os, time
import torch
from torch import nn
from encode import *

torch.set_num_threads(2)
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


class Value(nn.Module):
    def __init__(self, width=40):
        super().__init__()
        self.ids = nn.Embedding(8192, 16, padding_idx=0)
        self.encode = nn.Sequential(nn.Linear(60, width), nn.SiLU(), nn.Linear(width, width))
        self.player = nn.Sequential(nn.Linear(2 * width, width), nn.SiLU(), nn.Linear(width, width))
        self.enemy = nn.Sequential(nn.Linear(2 * width, width), nn.SiLU(), nn.Linear(width, width))
        self.read = nn.Sequential(nn.Linear(3 * width, width), nn.SiLU(), nn.Linear(width, width))
        self.head = nn.Sequential(nn.Linear(2 * width, width), nn.SiLU(), nn.Linear(width, 1))

    def forward(self, table, indices, groups):
        r = table[indices.long()]
        x = self.encode(torch.cat([self.ids(r[:, :, 1:4].long()).flatten(-2), r[:, :, 4:]], -1))
        g = r[:, :, 0].long()

        def pool(z):
            shape = (len(z), groups, z.size(-1))
            return z.new_zeros(shape).scatter_add_(
                1, g.unsqueeze(-1).expand_as(z), z * (indices != 0).unsqueeze(-1)
            )

        pooled = pool(x) / 5
        local = torch.cat((x, pooled.gather(1, g.unsqueeze(-1).expand_as(x))), -1)
        p = pool(self.player(local))[:, 0] / 5
        e = pool(self.enemy(local))[:, 1:] / 2
        alive = pool(torch.ones_like(x[:, :, :1]))[:, 1:] > 0
        each = self.read(
            torch.cat((e, e.sum(1, keepdim=True).expand_as(e) / 3, p[:, None].expand_as(e)), -1)
        )
        return self.head(torch.cat((p, (each * alive).sum(1)), 1)).flatten()


def tensor(x):
    return torch.as_tensor(x, device=DEVICE)


def dataset(rows):
    boards, labels, meta, fights = rows
    arr = np.zeros((len(boards), max(map(len, boards))), dtype=np.int32)
    for i, row in enumerate(boards):
        arr[i, : len(row)] = row
    return tensor(arr), tensor(np.asarray(labels, np.float32)), meta, fights


def save(path, obj):
    tmp = path.with_suffix(".writing")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False), encoding="utf8")
    tmp.replace(path)


def metrics(err):
    return dict(
        n=len(err),
        mae=float(np.abs(err).mean()),
        rmse=float(np.sqrt((err**2).mean())),
        bias=float(err.mean()),
    )


@torch.no_grad()
def errors(model, tab, groups, panel):
    xs, ys, _, _ = panel
    return (torch.cat([model(tab, x, groups) for x in xs.split(256)]) - ys).cpu().numpy()


def fit(n, max_steps, cutoff):
    if (OUT / "sealed.json").exists():
        raise FileExistsError("Formal weights have been sealed")
    started = time.time()
    torch.manual_seed(1201)
    rng = np.random.default_rng(1201)
    inv = Inventory()
    train = dataset(load("train", inv, n))
    dev = dataset(load("dev", inv, 100000))
    xs, ys, meta, fights = train
    assert len(fights) == n and set(fights).isdisjoint(dev[3])
    tab = tensor(np.asarray(inv.table, np.float32))
    groups = 1 + int(tab[:, 0].max().item())
    model = Value().to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=0.001)
    initial = hashlib.sha256(
        b"".join(v.cpu().numpy().tobytes() for v in model.state_dict().values())
    ).hexdigest()
    MODELS.mkdir(parents=True, exist_ok=True)
    curve = []
    best = float("inf")
    seen = np.zeros(len(ys), bool)
    losses = []
    for step in range(1, max_steps + 1):
        idx = rng.integers(len(ys), size=128)
        seen[idx] = True
        x = xs[idx]
        y = ys[idx]
        pred = model(tab, x, groups)
        loss = (pred - y).square().mean()
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 10)
        opt.step()
        losses.append(loss.detach())
        if step % 128 == 0:
            err = errors(model, tab, groups, dev)
            score = metrics(err)
            curve.append(
                dict(
                    step=step,
                    presentations=step * 128,
                    distinct_c_seen=int(seen.sum()),
                    train_rmse=float(torch.stack(losses).mean().sqrt()),
                    dev=score,
                    seconds=time.time() - started,
                )
            )
            losses = []
            if score["rmse"] < best:
                best = score["rmse"]
                path = MODELS / f"n{n}.pt"
                torch.save(
                    dict(model=model.state_dict(), step=step, train=n, initial=initial),
                    path.with_suffix(".tmp"),
                )
                path.with_suffix(".tmp").replace(path)
            save(
                OUT / f"curve-{n}.json",
                dict(
                    worlds=len(set(w for w, _ in fights)),
                    fights=n,
                    C=len(ys),
                    dev_worlds=len(set(w for w, _ in dev[3])),
                    dev_fights=len(dev[3]),
                    dev_C=len(dev[1]),
                    initial=initial,
                    device=DEVICE,
                    rows=curve,
                ),
            )
            if (
                step >= max(2048, 3 * len(ys) // 128)
                and min(row["dev"]["rmse"] for row in curve[-8:]) > best
            ):
                break
            if time.time() > cutoff:
                break
    print(n, curve[-1], flush=True)


def confirm(ns):
    inv = Inventory()
    data = dataset(load("confirm", inv, 100000))
    tab = tensor(np.asarray(inv.table, np.float32))
    groups = int(tab[:, 0].max().item()) + 1
    ledger = {}
    summary = {}
    for n in ns:
        model = Value().to(DEVICE)
        state = torch.load(MODELS / f"n{n}.pt", map_location=DEVICE, weights_only=False)
        model.load_state_dict(state["model"])
        err = errors(model, tab, groups, data)
        ledger[str(n)] = (err + data[1].cpu().numpy()).tolist()
        bins = collections.defaultdict(list)
        for i, (world, f, step, room, enc, h, r, d, p, opening) in enumerate(data[2]):
            for key in [
                "all",
                "drinks/any" if p else "drinks/zero",
                "entry/belt" if opening else "entry/empty",
                "room/" + room,
                "enc/" + enc,
                "hp/" + str((h // 20) * 20),
                "round/" + str(min(r, 10)),
                "deck/" + str((d // 4) * 4),
            ]:
                bins[key].append(i)
        summary[str(n)] = {k: metrics(err[v]) for k, v in bins.items()}
    path = ASSETS / "experiment-logs/rep12a-v1/confirm-predictions.json.gz"
    path.write_bytes(
        gzip.compress(
            json.dumps(dict(meta=data[2], target=data[1].cpu().tolist(), pred=ledger)).encode(), 1
        )
    )
    save(
        OUT / "confirm.json",
        dict(
            worlds=len(set(w for w, _ in data[3])),
            fights=len(data[3]),
            c=len(data[2]),
            metrics=summary,
        ),
    )


if __name__ == "__main__":
    import sys

    if sys.argv[1] == "fit":
        fit(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]))
    else:
        confirm(list(map(int, sys.argv[2:])))
