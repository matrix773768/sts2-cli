"""Post-lock diagnostic. Drop strictly constant coordinates using training features alone."""

from study import *
from analyze import table, load, interval
from model1 import restore, predict, Samples
import torch


def freeze(d, z):
    ds = Samples(OUT / "combat2")
    train = ds.X[ds.subset(0)]
    drop = np.ptp(train, axis=0) == 0
    e = train[:, 136:336].reshape(-1, 40)[train[:, 336:341].reshape(-1) > 0]
    drop[136:336] = np.tile(np.ptp(e, axis=0) == 0, 5)
    drop[336:341] = False
    info = read(d / "frozen.json")
    a = info["pick"]["P"]
    model = restore(STUDENT / (a + ".pt"))
    # Offline, frozen parameter transform. Zero inverse scale removes random,
    # never-trained weights. The active training predictions must not move.
    with torch.inference_mode():
        original = predict(model, ds, 0)[:, 0]
        model.inv[drop] = 0
        diff = float(abs(original - predict(model, ds, 0)[:, 0]).max())
        assert diff < 1.0e-4
        model.export(z / "masked.bin")
        b = (z / "masked.bin").read_bytes()
        path = z / f"P{a}.bin"
        write(path, b"NN1P" + b[4:])
    meta = dict(info, drop=np.flatnonzero(drop).tolist(), max_train_error=diff, n=len(train))
    meta["pins"][str(path.relative_to(REPO.parent))] = pin(path)
    write(z / "frozen.json", meta)
    print("Frozen", diff, drop.sum(), flush=True)
    return drop


def run(d, z):
    guard()
    z.mkdir(exist_ok=False)
    drop = freeze(d, z)
    selected = read(d / "frozen.json")["pick"]["P"]
    initial = restore(STUDENT / (selected + ".pt")).mean.numpy()
    results = []
    cases = []
    nonzero = collections.Counter()
    count = 0
    with Engine(z, "full") as host:
        for rank, w, rows in panel():
            v = load(d / "panel" / f"{rank}.gz")
            ch = paths(rows)
            for q in v["dump"]:
                if len(q) == 1:
                    continue
                nonzero.update(
                    np.flatnonzero((abs(np.array(q[3:]) - initial) > 1.0e-6) & drop).tolist()
                )
                count += 1
            entry = dict(rank=rank, donor=rows[0]["donor"], enemy=rows[0]["enemy"])
            y = np.array([float(t["V"]) for t in rows])
            sets = []
            for k in range(3):
                key = f"E{k}"
                base = host.price(w, ch, k)[0]
                a = np.array(base["values"])
                old = np.array(v["arms"][key]["selected"]["values"])
                entry[key + "mae"] = float(abs(a - y).mean())
                entry[key + "regret"] = float(y[a.argmin()] - y.min())
                entry[key + "changed"] = int(a.argmin() != old.argmin())
                entry[key + "gain"] = float(y[old.argmin()] - y[a.argmin()])
                sets.append(base)
            cases.append(entry)
            results.append(dict(rank=rank, sets=sets))
    write(z / "results.json", results)
    table(DOC / "SHIFT.csv", cases)
    summary = dict(changed_lanes=nonzero, quoted=count)
    for k in range(3):
        tag = f"E{k}"
        arr = np.array([t for b in results for t in b["sets"][k]["values"]])
        y = np.array([float(r["V"]) for _, _, rows in panel() for r in rows])
        summary[tag] = dict(
            mae=float(abs(arr - y).mean()),
            gain=interval(cases, tag + "gain", "donor"),
            regret=interval(cases, tag + "regret", "donor"),
            changed=sum(s[tag + "changed"] for s in cases),
        )
    write(DOC / "SHIFT.json", summary)
    print(summary)


if __name__ == "__main__":
    torch.set_num_threads(2)
    run(OUT / sys.argv[1], OUT / sys.argv[2])
