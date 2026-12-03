"""Calibrate on dev simulation counts only, then run an untouched cost-control panel."""

from collections import Counter
from runner import *
from statistics_value import clustered
import runner, replay

METER = assets.resolve("engine-builds/rep12a1-meter-v1/target/release/rep12a1_meter.exe")


def totals(folder):
    total = Counter()
    rows = {}
    for p in sorted(folder.glob("*.gz")):
        for r in read(p)["rows"]:
            menus = r["menus"]
            k = (r["world"], r["entry_step"])
            assert k not in rows
            rows[k] = (r["hp"], int(r["win"]))
            total.update(
                fights=1,
                steps=sum(m["stats"].get("steps", 0) for m in menus),
                queries=len(menus),
                comparable=sum(m["count"] >= 2 for m in menus),
                changed=sum(m.get("chosen", 0) != 0 for m in menus),
                hp=r["hp"],
                wins=r["win"],
            )
    return total, rows


def main():
    original = runner.EXE
    runner.EXE = METER
    torch.set_num_threads(1)
    ref, _ = totals(LOG / "dev-corrected" / "B")
    score = Score()
    xs = roots("dev", 64)
    # Check the default against stored deployed open menus before applying any cap.
    sample = xs[:4]
    from search_accept import essentials

    assert essentials(run(sample, "C", score)) == essentials(
        read(LOG / "dev-corrected" / "C" / "00000.json.gz")
    )
    counts = {}
    for limit in range(1, 7):
        chunks = [
            [(dict(j, transition_limit=limit), f) for j, f in xs[i : i + 4]]
            for i in range(0, len(xs), 4)
        ]

        def steps(chunk):
            return sum(
                m["stats"]["steps"] for r in run(chunk, "C", score)["rows"] for m in r["menus"]
            )

        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            counts[limit] = sum(pool.map(steps, chunks))
    limit = min(counts, key=lambda k: abs(counts[k] - ref["steps"]))
    write(
        OUT / "cost-selected.json",
        dict(
            target=ref["steps"],
            trials=counts,
            chosen=limit,
            development_fights=len(xs),
            binary=assets.entry(METER),
        ),
    )
    assert len(list((DATA / "cost").glob("*.gz"))) == 16
    # Original B uses the primary sealed binary. Only C uses the calibrated meter.
    runner.EXE = original
    execute("cost", 128, "B", "cost-control")
    runner.EXE = METER
    execute("cost", 128, "C", "cost-control", limit)
    a, x = totals(LOG / "cost-control" / "B")
    b, y = totals(LOG / "cost-control" / "C")
    assert x.keys() == y.keys()
    costs = {}
    keys = sorted(x)
    for arm, vals in (("B", a), ("C", b)):
        costs[arm] = dict(
            **vals, wall_seconds=read(LOG / "cost-control" / arm / "clock.json")["seconds"]
        )
    contrasts = {
        k: clustered([r[0] for r in keys], [y[r][i] - x[r][i] for r in keys])
        for i, k in enumerate(["hp", "win"])
    }
    audit_arms = "BC"
    replay.audit("cost-control", "cost", 128, audit_arms)
    write(
        OUT / "cost-control.json",
        dict(
            arms=costs,
            worlds=len(set(k[0] for k in keys)),
            fights=len(keys),
            cap=limit,
            contrasts=contrasts,
            rescue=sum(y[r][1] > x[r][1] for r in keys),
            extra_deaths=sum(y[r][1] < x[r][1] for r in keys),
            certificate=read(OUT / "cost-control-replay.json"),
        ),
    )


if __name__ == "__main__":
    main()
