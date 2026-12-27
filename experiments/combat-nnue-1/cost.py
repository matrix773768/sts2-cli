"""Compute cost and policy values for alternatives on the same public moves, build and CPU."""

from analyze import *


def measure(z):
    guard()
    d = z / "alternatives"
    d.mkdir(exist_ok=False)
    modes = dict(E0=(0, 1), E1=(1, 1), E2=(2, 1), T0=(0, 0), T1=(1, 0))
    byroot = []
    with Engine(z, "full") as host:
        roots = list(panel())
        for j, (rank, w, rows) in enumerate([roots[1], *roots], -1):
            choices = paths(rows)
            ref = load(z / "panel" / (rank + ".gz"))
            trial = {}
            seq = list(modes)
            k = j % 5
            for name in seq[k:] + seq[:k]:
                depth, method = modes[name]
                result = host.price(w, choices, depth, kind=method)[0]
                if name.startswith("E"):
                    same(result, ref["arms"][name]["selected"])
                else:
                    assert (
                        max(abs(float(a[name]) - b) for a, b in zip(rows, result["values"]))
                        < 0.00001
                    )
                trial[name] = result
                if j >= 0:
                    byroot.append(
                        dict(
                            rank=rank,
                            method=name,
                            **{
                                key: result["stats"][key]
                                for key in (
                                    "ns",
                                    "wall",
                                    "net_calls",
                                    "net_ns",
                                    "tail_nodes",
                                    "tail_edges",
                                    "actions",
                                    "walks",
                                )
                            },
                        )
                    )
            if j >= 0:
                write(d / (rank + ".json"), trial)
    table(DOC / "COST.csv", byroot)
    for name in modes:
        selected = [x for x in byroot if x["method"] == name]
        print(
            name,
            round(sum(t["ns"] for t in selected) / 28e6, 3),
            sum(t["net_calls"] for t in selected),
        )


if __name__ == "__main__":
    measure(OUT / sys.argv[1])
