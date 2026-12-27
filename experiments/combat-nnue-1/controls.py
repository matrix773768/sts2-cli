"""Matched execution check. Locked policies only, no changes to any search rule."""

from analyze import *
from contextlib import ExitStack


def gather(z):
    guard()
    dest = z / "control"
    dest.mkdir(exist_ok=False)
    with ExitStack() as stack:
        new = stack.enter_context(Engine(z, "full"))
        old = stack.enter_context(Engine(z, "full", old=True))
        for rank, w, rows in panel():
            ch = paths(rows)
            result = {}
            for k, engine, depth, method in [("old2", old, 2, 2), ("T1", new, 1, 0)]:
                result[k] = [
                    engine.price(w, ch, depth, kind=method, n=72, salt=s)[0]
                    for s in (0x3917F, 0xD41E9)
                ]
            write(dest / (rank + ".json"), result)
            print(rank, flush=True)


def control(z):
    records = []
    keys = ["E0", "E1", "E2", "old2", "T0", "T1"]
    for rank, w, rows in panel():
        d = load(z / "panel" / (rank + ".gz"))
        ref = read(z / "control" / (rank + ".json"))
        t = dict(rank=rank, donor=rows[0]["donor"])
        for i, key in enumerate(keys):
            if i < 3:
                price = d["arms"][key]["selected"]["values"]
                shifts = d["self"][i]
            elif key == "old2":
                price = d["arms"]["E2"]["old"]["values"]
                shifts = ref[key]
            else:
                price = [float(q[key]) for q in rows]
                shifts = ref[key] if key == "T1" else d["self"][0]
            assert all(t0["stats"]["cuts"] == 0 for t0 in shifts)
            a = np.array([s["values"] for s in shifts])
            j = int(np.argmin(price))
            t[key] = a[:, j].mean()
            t[key + "_first"] = j
            t[key + "_ownmae"] = np.abs(a.mean(0) - price).mean()
            t[key + "_fixed"] = np.mean([q["values"][j] for q in d["self"][0]])
        t["first_gain"] = t["E0"] - t["E2_fixed"]
        t["inner_gain"] = t["E2_fixed"] - t["E2"]
        t["over_old"] = t["old2"] - t["E2"]
        t["over_T1"] = t["T1"] - t["E2"]
        t["over_T0"] = t["T0"] - t["E2"]
        records.append(t)
    table(DOC / "EXEC.csv", records)
    stats = {
        k: interval(records, k, "donor")
        for k in records[0]
        if k not in ("rank", "donor") and "_first" not in k
    }
    write(DOC / "EXEC.json", stats)
    print({k: stats[k] for k in ["first_gain", "inner_gain", "over_old", "over_T1", "over_T0"]})


def paired_clocks(z):
    data = list(csv.DictReader((DOC / "TIME-ROOTS.csv").open()))
    groups = collections.defaultdict(list)
    ids = {rank: rows[0]["donor"] for rank, _, rows in panel()}
    for t in data:
        groups[t["rank"], t["mode"]].append(t)
    byroot = []
    for rank in ids:
        r = dict(rank=rank, donor=ids[rank])
        for m in MODES:
            times = groups[rank, m]
            assert len(times) == 4
            r[m] = float(np.mean([int(t["ns"]) / 1e6 for t in times]))
            r[m + "_rest"] = float(
                np.mean([(int(t["ns"]) - int(t["net_ns"])) / 1e6 for t in times])
            )
            r[m + "_diff"] = r[m] - r["full"]
            r[m + "_extra"] = r[m + "_rest"] - r["full_rest"]
        byroot.append(r)
    table(DOC / "TIME-PAIRED.csv", byroot)
    write(
        DOC / "TIME-PAIRED.json",
        {k: interval(byroot, k, "donor") for k in byroot[0] if k.endswith(("diff", "extra"))},
    )


if __name__ == "__main__":
    root = OUT / sys.argv[1]
    if "measure" in sys.argv:
        gather(root)
    control(root)
    paired_clocks(root)
