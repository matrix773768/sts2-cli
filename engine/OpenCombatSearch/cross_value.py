"""REP-12A.1 training on the frozen REP-12A ordered prefix."""

import sys, time, math, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "CombatValue"
sys.path.insert(0, str(PRIOR))
import train as old
from train import torch, nn, np, Inventory, load, dataset, tensor, errors, metrics, save

OUT = old.REPO / "experiments/m1-rep-12a1"
MODELS = old.ASSETS / "checkpoints/rep12a1-v1"
LOG = old.ASSETS / "experiment-logs/rep12a1-v1"
for path in (OUT, MODELS, LOG):
    path.mkdir(parents=True, exist_ok=True)


class Value(old.Value):
    def __init__(self, width=40):
        super().__init__(width)
        self.query = nn.Linear(2 * width, 16)
        self.key = nn.Linear(width, 16)
        self.value = nn.Linear(width, width)

    def combine(self, p_entities, e, p, mask, alive):
        others = e.sum(1, keepdim=True).expand_as(e) / 3
        q = self.query(torch.cat((e, others), -1))
        logits = torch.bmm(q, self.key(p_entities).transpose(1, 2)) * 0.25
        weights = logits.masked_fill(~mask[:, None, :], -1e9).softmax(-1)
        context = torch.bmm(weights, self.value(p_entities))
        each = self.read(torch.cat((e, others, context), -1))
        return self.head(torch.cat((p, (each * alive).sum(1)), 1)).flatten()

    def forward(self, table, indices, groups):
        r = table[indices.long()]
        x = self.encode(torch.cat((self.ids(r[:, :, 1:4].long()).flatten(-2), r[:, :, 4:]), -1))
        g = r[:, :, 0].long()

        def pool(z):
            return z.new_zeros((len(z), groups, z.size(-1))).scatter_add_(
                1, g.unsqueeze(-1).expand_as(z), z * (indices != 0).unsqueeze(-1)
            )

        grouped = pool(x) / 5
        local = torch.cat((x, grouped.gather(1, g.unsqueeze(-1).expand_as(x))), -1)
        players = self.player(local)
        p = pool(players)[:, 0] / 5
        e = pool(self.enemy(local))[:, 1:] / 2
        alive = pool(torch.ones_like(x[:, :, :1]))[:, 1:] > 0
        return self.combine(players, e, p, (g == 0) & (indices != 0), alive)


def train():
    if (OUT / "model-seal.json").exists():
        raise FileExistsError("sealed")
    start = time.time()
    torch.manual_seed(1201)
    rng = np.random.default_rng(1201)
    inv = Inventory()
    xs, ys, meta, fights = dataset(load("train", inv, 262144))
    dev = dataset(load("dev", inv, 100000))
    assert len(ys) == 862588 and len(fights) == 262144 and len(dev[1]) == 12008
    tab = tensor(np.asarray(inv.table, np.float32))
    groups = int(tab[:, 0].max()) + 1
    model = Value().to(old.DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=0.001)
    begin = time.time()
    best = float("inf")
    rows = []
    losses = []
    for step in range(1, 21761):
        idx = rng.integers(len(ys), size=128)
        loss = (model(tab, xs[idx], groups) - ys[idx]).square().mean()
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 10)
        opt.step()
        losses.append(loss.detach())
        if step % 128:
            continue
        metric = metrics(errors(model, tab, groups, dev))
        v = metric["rmse"]
        rows.append(
            dict(
                step=step,
                dev=metric,
                train_rmse=float(torch.stack(losses).mean().sqrt()),
                presentations=step * 128,
                seconds=time.time() - begin,
            )
        )
        losses = []
        tags = []
        if v < best:
            best = v
            tags.append("best")
        if step in (20736, 21760):
            tags.append(str(step))
        for tag in tags:
            path = MODELS / f"cross-{tag}.pt"
            torch.save(
                dict(model=model.state_dict(), step=step, dev=metric), path.with_suffix(".tmp")
            )
            path.with_suffix(".tmp").replace(path)
        save(
            OUT / "training-curve.json",
            dict(
                parameters=sum(x.numel() for x in model.parameters()),
                load_seconds=begin - start,
                rows=rows,
            ),
        )
        if time.time() > float(os.environ["REP12A1_CUTOFF"]):
            break
    print(rows[-1], flush=True)


if __name__ == "__main__":
    import os

    train()
