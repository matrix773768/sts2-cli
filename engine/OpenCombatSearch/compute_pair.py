"""Paired optimizer-time control on identical tensors. Separate weights from deployment choices."""

import time, copy, json
from cross_value import *


def main():
    start = time.time()
    inv = Inventory()
    xs, y, _, fights = dataset(load("train", inv, 262144))
    dev = dataset(load("dev", inv, 100000))
    assert len(y) == 862588
    tab = tensor(np.asarray(inv.table, np.float32))
    g = 1 + int(tab[:, 0].max())
    nets = {}
    opts = {}
    rngs = {}
    elapsed = {k: 0.0 for k in ["old", "cross"]}
    steps = {k: 0 for k in elapsed}
    for k, typ in (("old", old.Value), ("cross", Value)):
        torch.manual_seed(1201)
        nets[k] = typ().to(old.DEVICE)
        opts[k] = torch.optim.AdamW(nets[k].parameters(), lr=0.001)
        rngs[k] = np.random.default_rng(1201)
    rows = []
    ready = time.time()
    while steps["old"] < 20736 or elapsed["cross"] < elapsed["old"]:
        if time.time() > int(__import__("os").environ["REP12A1_CUTOFF"]):
            raise TimeoutError("compute reserve")
        k = "cross" if elapsed["cross"] < elapsed["old"] else "old"
        if steps["old"] >= 20736:
            k = "cross"
        net = nets[k]
        opt = opts[k]
        torch.cuda.synchronize()
        begin = time.perf_counter()
        for _ in range(128):
            idx = rngs[k].integers(len(y), size=128)
            loss = (net(tab, xs[idx], g) - y[idx]).square().mean()
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 10)
            opt.step()
        torch.cuda.synchronize()
        elapsed[k] += time.perf_counter() - begin
        steps[k] += 128
        rows.append(dict(arm=k, step=steps[k], optimizer_seconds=elapsed[k]))
        if len(rows) % 16 == 0:
            save(OUT / "compute-progress.json", dict(steps=steps, seconds=elapsed))
    result = {}
    for k in steps:
        metric = metrics(errors(nets[k], tab, g, dev))
        path = MODELS / f"time-control-{k}.pt"
        torch.save(dict(model=nets[k].state_dict(), step=steps[k], dev=metric), path)
        result[k] = dict(
            step=steps[k],
            optimizer_seconds=elapsed[k],
            updates_per_second=steps[k] / elapsed[k],
            dev=metric,
        )
    save(OUT / "time-control.json", dict(load_seconds=ready - start, rows=rows, arms=result))


if __name__ == "__main__":
    main()
