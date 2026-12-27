"""Check complete paired mathematical trajectories on one prelocked panel.
Python 3.10+, standard library only. See START-HERE.md for CSV layout.
Each donor has equal weight. The CI is conditional on the trained weights.
"""
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import fmean
import argparse
import csv
import json
import math

KEY = ("donor", "entry", "condition")


def rows(path, columns):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        if len(set(header)) != len(header) or not set(columns) <= set(header):
            raise ValueError(f"{path}: missing or duplicate header")
        for i, row in enumerate(reader, start=2):
            if None in row or any(not (row[c] or "").strip() for c in columns):
                raise ValueError(f"{path}:{i} malformed row")
            yield {c: row[c].strip() for c in columns}


def read(plan_file, result_file, arms, seeds):
    if not seeds or len(set(seeds)) != len(seeds) or "*" in seeds:
        raise ValueError("pass distinct training replicate names other than '*'")
    plan, owner = set(), {}
    for r in rows(plan_file, KEY):
        key = tuple(r[c] for c in KEY)
        d, e, _ = key
        if key in plan or owner.setdefault(e, d) != d:
            raise ValueError(f"duplicate plan row or ambivalent entry {key}")
        plan.add(key)
    if not plan:
        raise ValueError("empty plan")
    data = defaultdict(dict)
    for r in rows(result_file, KEY + ("arm", "seed", "paid", "status")):
        a, s = r["arm"], r["seed"]
        if a not in arms:
            continue
        k = tuple(r[c] for c in KEY)
        if s not in seeds and s != "*":
            raise ValueError(f"undeclared replicate {s}")
        if k not in plan or k in data[a, s] or r["status"] != "ok":
            raise ValueError(f"unplanned, duplicated or unresolved case {a} {s} {k}. Account separately.")
        y = float(r["paid"])
        if not math.isfinite(y) or y < 0:
            raise ValueError("expected cumulative nonnegative gross payment")
        data[a, s][k] = y
    for a in arms:
        shared = (a, "*") in data
        for s in seeds:
            if shared and (a, s) in data:
                raise ValueError(f"{a} has both shared and seed-specific baselines")
            values = data[a, "*" if shared else s]
            if values.keys() != plan:
                raise ValueError(f"{a} {s}: expected {len(plan)} paired cases, got {len(values)}")
    return sorted(plan), data


def percentile(ordered, p):
    x = (len(ordered) - 1) * p
    i = int(x)
    return ordered[i] + (x - i) * (ordered[math.ceil(x)] - ordered[i])


def summarize(plan, data, base, test, seeds, repeats, rng_seed):
    if base == test:
        raise ValueError("arms must differ")
    groups = defaultdict(lambda: defaultdict(list))
    for k in plan:
        groups[k[0]][k[1]].append(k)

    def donor_cost(arm, s, entries):
        table = data[arm, "*" if (arm, "*") in data else s]
        return fmean(fmean(table[k] for k in keys) for keys in entries.values())

    def per_seed(arm, s):
        return [donor_cost(arm, s, entries) for entries in groups.values()]

    x = [per_seed(base, s) for s in seeds]
    y = [per_seed(test, s) for s in seeds]
    diff = [fmean(a - b for a, b in zip(u, v)) for u, v in zip(zip(*x), zip(*y))]
    n = len(diff)
    ci = None
    if n > 1:
        rng = Random(rng_seed)
        boot = sorted(fmean(rng.choices(diff, k=n)) for _ in range(repeats))
        ci = [percentile(boot, p) for p in (.025, .975)]
    return dict(base=base, test=test, donors=n, entries=sum(map(len, groups.values())),
                cases=len(plan), base_cost=fmean(map(fmean, x)), test_cost=fmean(map(fmean, y)),
                saved_hp=fmean(diff), ci95_given_weights=ci,
                by_seed={s: fmean(a-b for a, b in zip(i, j)) for s, i, j in zip(seeds, x, y)},
                better_tied_worse=[sum(a > 1e-10 for a in diff), sum(abs(a) <= 1e-10 for a in diff),
                                    sum(a < -1e-10 for a in diff)],
                drop_largest_positive=((math.fsum(diff)-max(diff))/(n-1)
                                       if n > 1 and max(diff) > 0 else None),
                worst_donor_gain=min(diff))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("results", type=Path)
    p.add_argument("--pair", nargs=2, action="append", required=True, metavar=("BASE", "TEST"))
    p.add_argument("--seeds", nargs="+", default=["main"])
    p.add_argument("--repeats", type=int, default=10000)
    p.add_argument("--rng", type=int, default=32791)
    args = p.parse_args()
    if args.repeats < 2:
        p.error("bootstrap repeats must be >= 2")
    plan, data = read(args.plan, args.results, {x for pair in args.pair for x in pair}, args.seeds)
    pairs = [summarize(plan, data, a, b, args.seeds, args.repeats, args.rng) for a, b in args.pair]
    print(json.dumps(dict(seed=args.rng, repeats=args.repeats, pairs=pairs), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
