"""Synthetic unseen-start check and table consistency. No optimizer or checkpoint choices."""

from model1 import *
from analyze import table


def run():
    loc = OUT / "combat2"
    ds = Samples(loc)
    assert read(loc / "generator.json")["sum"] == pin(loc / "sim.npz")
    # All episodes of an opening have the same split. Reconstruct the physical rows.
    count = 0
    unique = [set() for _ in range(3)]
    bygroup = np.array([m["split"] for m in ds.meta])[ds.owners]
    for j in range(4):
        a = np.fromfile(loc / f"{j}.dat", "<f4").reshape(-1, 377)
        ids = a[:, 0].astype("i4") + j * 3600
        sl = slice(count, count + len(ids))
        assert np.array_equal(a[:, 20:], ds.X[sl])
        assert np.array_equal(a[:, 2], ds.fee[sl]) and np.array_equal(a[:, 3], ds.y[sl])
        for k in range(3):
            unique[k].update(np.unique(ids[bygroup[sl] == k]).tolist())
        count += len(ids)
    assert all(split(f"train-synthetic-{j}") == k for k, g in enumerate(unique) for j in g)
    assert count == len(ds.X) == 139774
    rows = []
    for a in "ABC":
        m = restore(loc / "study" / (a + ".pt"))
        pick = read(loc / "study/pick.json")["pick"]
        x = ds.subset(2)
        est = predict(m, ds, 2)
        metrics = evaluate(ds.view(2), est[:, 0], ds.y[x], ds.fee[x])[0]
        rows.append(dict(arm=a, primary=int(a == pick), **metrics))
    table(DOC / "SYNTHETIC.csv", rows)
    print("observed synthetic starts", list(map(len, unique)), rows)


if __name__ == "__main__":
    torch.set_num_threads(2)
    run()
