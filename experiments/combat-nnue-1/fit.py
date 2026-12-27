"""Paired distillation and genuine pending-event returns. No holdout selection."""

from model1 import *
import time, copy


def fit(ds, dest, arm, steps, seed, dev):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    start = time.perf_counter()
    tr = ds.subset(0)
    mo = Price(arm, scale(ds.X[tr])).to(dev)
    opt = torch.optim.AdamW(mo.parameters(), lr=0.002, weight_decay=0.0005)
    ix = ds.subset(1)
    views = ds.view(1)
    X, y, parent = [torch.tensor(z, device=dev) for z in [ds.X, ds.y, ds.parent]]
    trmenu = np.flatnonzero([m["split"] == 0 for m in ds.meta])
    starts, nums = ds.groups[0].T
    log = []
    best = None
    for j in range(1, steps + 1):
        sel = rng.integers(0, len(starts), 384)
        a, n = starts[sel], nums[sel]
        ii = rng.integers(0, n)
        jj = (ii + rng.integers(1, np.maximum(n, 2))) % n
        ids = torch.tensor(np.r_[a + ii, a + jj], device=dev)
        owner = torch.tensor(trmenu[sel], device=dev)
        b = X[ids]
        target = y[ids]
        pred = mo(b)
        err = (pred - target) / 8
        u, v = err.chunk(2)
        # Same-origin differences of remaining loss. Already paid cost is always added explicitly.
        gap = target[: len(sel)] - target[len(sel) :]
        rd = b[: len(sel), 341:] - b[len(sel) :, 341:]
        approx = (mo.resource(parent[owner]) * rd).sum(1)
        loss = (
            err.square().mean()
            + 2 * (u - v).square().mean()
            + 0.25 * ((approx - gap) / 8).square().mean()
        )
        for g in opt.param_groups:
            g["lr"] = 0.0025 * (0.1 + 0.9 * (1 - j / steps))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(mo.parameters(), 5.0)
        opt.step()
        if j % max(1, steps // 10) == 0 or j == steps:
            p = predict(mo, ds, 1)
            stats = evaluate(views, p[:, 0], ds.y[ix], ds.fee[ix])[0]
            stats["resource"] = evaluate(views, p[:, 1], ds.y[ix], ds.fee[ix])[0]["regret"]
            log.append(dict(step=j, **stats))
            key = (stats["regret"], stats["centered"])
            if best is None or key < best[0]:
                best = key, j, copy.deepcopy(mo.state_dict())
            print(
                arm,
                j,
                "mae,centered,regret,rank,resource",
                *(round(stats[k], 4) for k in ("mae", "centered", "regret", "rank", "resource")),
                round(time.perf_counter() - start, 2),
                flush=True,
            )
    mo.load_state_dict(best[2])
    mo.cpu().eval()
    mo.export(dest / f"{arm}.bin")
    with (dest / f"{arm}.pt").open("xb") as f:
        torch.save(dict(arm=arm, state=mo.state_dict()), f)
    write(
        dest / f"{arm}.json",
        dict(
            step=best[1],
            key=best[0],
            seed=seed,
            log=log,
            sha=pin(dest / f"{arm}.bin"),
            elapsed=time.perf_counter() - start,
        ),
    )
    return best[0]


if __name__ == "__main__":
    guard()
    loc = OUT / sys.argv[1]
    dest = loc / sys.argv[2]
    dest.mkdir(exist_ok=False)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    torch.set_num_threads(2)
    ds = Samples(loc)
    print(dev, [len(g) for g in ds.groups], [len(ds.subset(k)) for k in range(3)])
    steps = int(sys.argv[3])
    result = {a: fit(ds, dest, a, steps, 263971, dev) for a in sys.argv[4]}
    write(
        dest / "pick.json",
        dict(
            results=result,
            pick=min(result, key=result.get),
            steps=steps,
            torch=str(torch.__version__),
        ),
    )
