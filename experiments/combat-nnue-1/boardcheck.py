"""Cold Python reconstruction, native FP32 delta validation and root-level metrics."""

from build1 import compile_one
from study import GENERAL, MODES
from model1 import *
from prepare import load_teacher, latent, assemble, token
import subprocess, collections, csv, time, struct, io


def stream(loc, ds, test, dest):
    source = np.load(loc / "menus.npz")
    proj = np.load(loc / "features.npz")
    groups = proj["groups"]
    ids, root, bank = source["idx"], source["roots"], source["bank"]
    # The exact inputs are projected anew. Terminal nodes are never sent to this model.
    net = load_teacher()
    table = torch.from_numpy(bank)
    truth, latency = [], []

    def packet(ix, r):
        ix = np.sort(ix[ix != 0])
        return r.tobytes() + struct.pack("<I", len(ix)) + ix.tobytes()

    with torch.inference_mode(), (dest / "boards.raw").open("xb") as o:
        o.write(struct.pack("<I", len(bank)))
        for g, b in zip(groups, bank):
            o.write(struct.pack("<I", g) + b.tobytes())
        o.write(struct.pack("<I", len(test)))
        for j in test:
            m = ds.meta[j]
            a, n = m["start"], m["n"]
            o.write(struct.pack("<I", n))
            o.write(packet(root[j], ds.parent[j, 40:]))
            for i in range(a, a + n):
                o.write(packet(ids[i], ds.X[i, 341:]))
            ix = ids[a : a + n]
            ix = torch.tensor(ix[:, : np.max((ix > 0).sum(1))])
            size = 1 + int(table[ix, 0].max())
            tic = time.perf_counter_ns()
            pred = net(table, ix, size).numpy()
            latency.append(time.perf_counter_ns() - tic)
            truth.extend(pred)
        val, grp = latent(net, table)
        assert np.array_equal(grp.numpy(), groups)
        assert np.max(abs(val.numpy() - proj["rows"])) < 1.0e-4
        # Projected identities, zone-order facts, and multiplicity.
        stats = collections.Counter()
        for j in test:
            m = ds.meta[j]
            cur = ids[m["start"] : m["start"] + m["n"]]
            for zone in (
                "bag",
                "discard",
                "top",
                "bottom",
                "powers",
                "epower",
                "relics",
                "potion",
                "exhaust",
            ):
                stats[zone] += int(np.any(bank[cur, 1] == token(zone)))
            stats["multi"] += int(np.any(bank[cur, 0] >= 2))
        err = float(np.max(np.abs(truth - ds.y[ds.subset(2)])))
        assert err < 0.001
    return dict(facts=stats, reference_max=err, old_forward_ns=latency)


def check(folder, tag):
    guard()
    picked = read(folder / "frozen.json")["pick"]["C"]
    loc = OUT / "data"
    ds = Samples(loc)
    dest = folder / tag
    dest.mkdir(exist_ok=False)
    cold = HERE / "src/boards.rs"
    compile_one(dest, "test", ["--test", cold, "-o", "test.exe"])
    subprocess.run([dest / "test.exe"], check=True)
    compile_one(dest, "board", [cold, "-o", "board.exe"])
    test = [j for j, m in enumerate(ds.meta) if m["split"] == 2]
    seeds = [{m["seed"] for m in ds.meta if m["split"] == k} for k in range(3)]
    assert all(not seeds[i] & seeds[k] for k in range(3) for i in range(k))
    assert all(m["split"] == split(m["seed"]) for m in ds.meta)
    print("held", len(test), [len(t) for t in seeds], flush=True)
    s = stream(loc, ds, test, dest)
    s["seeds"] = list(map(len, seeds))
    sub = ds.subset(2)
    # Official values() converts each FP32 loss to a Python float before HP subtraction.
    y, fee = ds.y[sub], ds.fee[sub]
    if tag != "boards2":
        fee = fee.astype(np.float64)
    s["negative"] = int((y < 0).sum())
    s["n"] = len(y)
    s["arms"] = {}
    inv = np.load(loc / "menus.npz")["idx"]
    pool = ds.view(2)
    out = []
    for arm in "ABC":
        net = restore(GENERAL / (arm + ".pt"))
        pred = predict(net, ds, 2)
        target = dest / f"{arm}.out"
        with (dest / f"{arm}.ns").open("xb") as f:
            subprocess.run(
                [
                    dest / "board.exe",
                    folder / f"C{arm}.bin",
                    loc / "stem.bin",
                    dest / "boards.raw",
                    target,
                ],
                stdout=f,
                check=True,
            )
        v = np.fromfile(target, "<f4").reshape(-1, 4)
        parity = np.max(abs(pred - v[:, [0, 2]]), axis=0)
        delta = float(np.max(abs(v[:, 0] - v[:, 1])))
        assert parity.max() < 0.002 and delta < 0.002
        mets, per = evaluate(pool, v[:, 1], y, fee)
        resources = evaluate(pool, v[:, 2], y, fee)[0]
        s["arms"][arm] = dict(
            metrics=mets,
            resource=resources,
            parity=parity.tolist(),
            incremental_max=delta,
            feature_max=float(v[:, 3].max()),
            negative=int((v[:, 1] < 0).sum()),
        )
        print(arm, mets, parity, delta, flush=True)
        if arm == picked:
            unique = []
            dedup = []
            for k, (j, (a, n)) in enumerate(zip(test, pool)):
                m = ds.meta[j]
                ix = inv[m["start"] : m["start"] + n]
                _, first = np.unique(ix, axis=0, return_index=True)
                dedup.append((len(unique), len(first)))
                unique.extend(a + np.sort(first))
                teacher = (fee + y)[a : a + n]
                student = (fee + v[:, 1])[a : a + n]
                t, u = int(teacher.argmin()), int(student.argmin())
                wrong = int((fee[a : a + n] + np.maximum(v[a : a + n, 1], 0)).argmin())
                pair = m["pair"]
                one = dict(
                    root=j,
                    owner=sha(str(m["seed"]).encode())[:12],
                    source=m["arm"],
                    room=m["room"],
                    n=n,
                    unique=len(first),
                    best=t,
                    chosen=u,
                    clipped=wrong,
                    mae=per[k, 0],
                    regret=per[k, 3],
                    rank=per[k, 6],
                    clipped_regret=teacher[wrong] - teacher[t],
                    pair_n=0,
                    changed="",
                    gain="",
                    advantage="",
                )
                if pair:
                    sel = [m["which"].index(p[0]) for p in pair]
                    after = np.array([p[1] for p in pair], float).mean(1)
                    b, c = int(teacher[sel].argmin()), int(student[sel].argmin())
                    one.update(
                        pair_n=len(pair[0][1]),
                        changed=int(b != c),
                        gain=after[c] - after[b],
                        advantage=after.max() - after[b],
                    )
                out.append(one)
            s["dedup"] = evaluate(dedup, v[unique, 1], y[unique], fee[unique])[0]
            s["unique"] = len(unique)
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(out)
    write(dest / "records.csv", f.getvalue().encode())
    write(dest / "checked.json", s)


if __name__ == "__main__":
    check(OUT / sys.argv[1], sys.argv[2])
