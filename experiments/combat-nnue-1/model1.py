"""One readout layout. The C and pending-event models never share a fitted parameter."""

from env1 import *
import numpy as np
import torch
from torch import nn

DIM = 357


# 40 context, 64 dynamic, 8 x 4 rank-one sum, 5 x 40 enemy, 5 masks, 16 resources.
def scale(train):
    def moments(x):
        return np.stack([x.mean(0, dtype="f8"), x.std(0, dtype="f8").clip(0.08)]).astype("f4")

    norm = moments(train)
    es = train[:, 136:336].reshape(-1, 40)
    live = train[:, 336:341].reshape(-1) > 0
    norm[:, 136:336] = np.tile(moments(es[live]), 5)
    norm[:, 336:341] = np.array([[0], [1]])
    return norm


class Price(nn.Module):
    def __init__(self, arm, norm):
        super().__init__()
        assert arm in "ABC"
        self.arm = arm
        self.register_buffer("mean", torch.tensor(norm[0]))
        self.register_buffer("inv", 1 / torch.tensor(norm[1]))
        self.static = nn.Linear(40, 32)
        self.mix = nn.Linear(32, 64)
        self.player = nn.Linear(80, 32)
        self.query = nn.Linear(16, 4)
        self.cross = nn.Linear(8, 32)
        self.enemy = nn.Linear(72, 16)
        self.head = nn.Linear(80, 32)
        self.value = nn.Linear(32, 1)
        # One set of local marginal prices per parent, not per candidate.
        self.local = nn.Linear(48, 32)
        self.prices = nn.Linear(32, 16)

    def forward(self, X):
        x = ((X - self.mean) * self.inv).clamp(-8, 8)
        ctx = self.static(x[:, :40])
        r = x[:, 341:]
        z = self.player(torch.cat((x[:, 40:104], r), 1))
        if self.arm != "A":
            a, b = self.mix(ctx.relu()).chunk(2, dim=1)
            z = z * (1 + 0.25 * a.clamp(-2, 2)) + b
        else:
            z = z + ctx
        if self.arm == "C":
            q = self.query(r).clamp(-2, 2)
            z = z + self.cross((x[:, 104:136].reshape(-1, 8, 4) * q[:, None, :]).sum(-1))
        z = z.relu()
        enemies = x[:, 136:336].reshape(-1, 5, 40)
        e = self.enemy(torch.cat((enemies, z[:, None, :].expand(-1, 5, -1)), 2)).relu()
        e = e * X[:, 336:341, None]
        summary = torch.cat((z, e.sum(1), e.amax(1), r), 1)
        return self.value(self.head(summary).relu()).flatten() * 8.0

    def resource(self, parent):
        # A parent sees only its own context and resources before any choices.
        c = ((parent[:, :40] - self.mean[:40]) * self.inv[:40]).clamp(-8, 8)
        r = parent[:, 40:]
        h = self.local(torch.cat([self.static(c).detach().relu(), r], 1)).relu()
        return self.prices(h) * 8.0

    @torch.no_grad()
    def export(self, f):
        with f.open("xb") as o:

            def emit(t):
                t.detach().cpu().numpy().astype("<f4").tofile(o)

            o.write(b"NN01" + self.arm.encode())
            emit(self.mean)
            emit(self.inv)
            for l in [
                self.static,
                self.mix,
                self.player,
                self.query,
                self.cross,
                self.enemy,
                self.head,
                self.value,
                self.local,
                self.prices,
            ]:
                emit(l.weight.T.contiguous())
                emit(l.bias)


def evaluate(offsets, pred, true, fee):
    rows = []
    for a, n in offsets:
        sl = slice(a, a + n)
        y = true[sl] + fee[sl]
        q = pred[sl] + fee[sl]
        j = q.argmin()
        err = q - y
        i, k = np.triu_indices(n, k=1)
        gap = y[i] - y[k]
        keep = abs(gap) > 0.01
        rank = (np.sign(gap[keep]) * np.sign((q[i] - q[k])[keep]) + 1) / 2
        rows.append(
            [
                np.mean(abs(err)),
                np.mean(err**2),
                np.mean((err - err.mean()) ** 2),
                y[j] - y.min(),
                float(y[j] - y.min() < 1.0e-4),
                float(y[np.argsort(q, kind="stable")[:3]].min() - y.min() < 1.0e-4),
                rank.mean() if len(rank) else np.nan,
                float(y[j] - y.min() > 1),
            ]
        )
    t = np.nanmean(rows, axis=0)
    t[1:3] = np.sqrt(t[1:3])
    return dict(
        zip(["mae", "rmse", "centered", "regret", "hit", "top3", "rank", "over1"], t.tolist())
    ), np.array(rows)


class Samples:
    def __init__(self, loc):
        self.loc = loc
        self.payment = (loc / "sim.npz").exists()
        if (loc / "features.npz").exists():
            d = np.load(loc / "features.npz")
            self.X, self.y, self.fee = d["X"], d["y"], -d["hp"].astype("f4")
            self.meta = read(loc / "menus.json")["menus"]
            self.parent = np.load(loc / "parents.npy")
        else:
            data = np.load(loc / "sim.npz")
            self.X, self.y, self.fee, self.parent = [data[k] for k in ("X", "y", "fee", "parent")]
            self.meta = [dict(start=int(i), n=int(n), split=int(t)) for i, n, t in data["groups"]]
        self.groups = [
            np.array([[m["start"], m["n"]] for m in self.meta if m["split"] == k], int).reshape(
                -1, 2
            )
            for k in range(3)
        ]
        self.owners = np.repeat(np.arange(len(self.meta)), [m["n"] for m in self.meta])
        assert len(self.owners) == len(self.X) == len(self.y) == len(self.fee)
        assert self.X.shape[1] == DIM and self.parent.shape == (len(self.meta), 56)
        assert [m["start"] for m in self.meta] == np.cumsum(
            [0] + [m["n"] for m in self.meta[:-1]]
        ).tolist()
        assert np.isfinite(self.X).all() and np.isfinite(self.y).all()

    def subset(self, k):
        return np.flatnonzero(np.array([m["split"] == k for m in self.meta])[self.owners])

    def view(self, k):
        g = self.groups[k]
        return list(zip(np.cumsum(np.r_[0, g[:-1, 1]]), g[:, 1]))


@torch.no_grad()
def predict(model, ds, k):
    dev = model.mean.device
    t = lambda a: torch.tensor(a, device=dev)
    idx = ds.subset(k)
    out = []
    for ids in np.array_split(idx, 1 + len(idx) // 4096):
        x = t(ds.X[ids])
        p = t(ds.parent[ds.owners[ids]])
        resource = (model.resource(p) * (x[:, 341:] - p[:, 40:])).sum(1)
        y = model(x)
        if ds.payment:
            y = y.clamp_min(0)
        out.append(torch.stack([y, resource], 1).cpu().numpy())
    return np.concatenate(out)


def restore(dest):
    state = torch.load(dest, map_location="cpu", weights_only=True)
    m = Price(state["arm"], np.array([[0.0] * DIM, [1.0] * DIM], dtype="f4"))
    m.load_state_dict(state["state"])
    return m.eval()
