#!/usr/bin/env python3
"""F11. Standalone descriptive checks, no model or game dependencies. Python 3.10+."""
import argparse
import csv
import json
import math
import random
import statistics as st
from collections import Counter, defaultdict

CELLS = ("1Elite", "1Boss", "2Elite", "2Boss")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def number(v, name="value"):
    v = float(v)
    require(math.isfinite(v), "nonfinite " + name)
    return v


def rows(path, fields):
    with open(path, newline="", encoding="utf-8-sig") as src:
        reader = csv.DictReader(src)
        header = reader.fieldnames or []
        require(len(header) == len(set(header)), "duplicate CSV column")
        require(not set(fields).difference(header), "expected fields " + ", ".join(fields))
        for i, r in enumerate(reader, 2):
            require(None not in r and all(r.get(k, "") and r[k].strip() for k in fields),
                    f"missing or malformed row {i}")
            yield {k: r[k].strip() for k in fields}


def terminal(r):
    h, w = number(r["hp"], "hp"), number(r["win"], "win")
    require(h >= 0 and w in (0, 1) and (w or h == 0), "bad native settlement")
    return h, int(w)


def percentile(values, q):
    x = sorted(values)
    i = (len(x) - 1) * q
    return x[int(i)] + (x[math.ceil(i)] - x[int(i)]) * (i - int(i))


def mix(branches):
    """Triples of exact probability, conditional mean and conditional variance."""
    require(branches and all(math.isfinite(p + mu + v) and 0 <= p <= 1 and v >= 0
                             for p, mu, v in branches), "invalid chance branch")
    require(abs(math.fsum(p for p, _, _ in branches) - 1.0) <= 1e-10, "probability mass")
    mu = math.fsum(p * m for p, m, _ in branches)
    return mu, math.fsum(p * (v + (m - mu)**2) for p, m, v in branches)


def cells_for(grouped):
    return {c: {d: st.fmean(ys) for d, ys in grouped[c].items()} for c in CELLS}


def balanced(table):
    return st.fmean(st.fmean(t.values()) for t in table.values())


def paired_ci(hpt, wint, count, seed):
    donors = sorted(set().union(*(set(t) for t in hpt.values())))
    rng = random.Random(seed)
    hps, wins = [], []
    for _ in range(count):
        times = Counter(rng.choices(donors, k=len(donors)))
        h, w = 0.0, 0.0
        for c in CELLS:
            den = sum(times[d] for d in hpt[c])
            if not den:
                break
            h += sum(times[d] * y for d, y in hpt[c].items()) / den
            w += sum(times[d] * y for d, y in wint[c].items()) / den
        else:
            hps.append(h / len(CELLS))
            wins.append(100 * w / len(CELLS))
    require(bool(hps), "no complete bootstrap replicate")
    return {"donors": len(donors), "draws": count, "seed": seed,
            "empty_cell_replicates_excluded": count - len(hps),
            "delta_hp_95": [percentile(hps, x) for x in (0.025, 0.975)],
            "delta_win_pp_95": [percentile(wins, x) for x in (0.025, 0.975)]}


def battles(data, a, b, count, seed):
    require(a != b and count > 0, "distinct arms and positive resamples required")
    arms = {a: {}, b: {}}
    for r in data:
        name, key = r["method"], r["id"]
        if name not in arms:
            continue
        require(r["cell"] in CELLS, "only four hard cells allowed")
        require(key not in arms[name], f"duplicate ({key}, {name})")
        t = number(r["seconds"], "seconds")
        require(t > 0, "timing must be positive")
        arms[name][key] = (r["cell"], r["donor"], *terminal(r), t)
    require(arms[a] and arms[a].keys() == arms[b].keys(), "empty or unpaired battle IDs")
    vectors = [defaultdict(lambda: defaultdict(list)) for _ in range(6)]
    saved = lost = 0
    ratios = []
    for key, (cell, donor, h, w, t) in arms[a].items():
        c, d, hb, wb, tb = arms[b][key]
        require((cell, donor) == (c, d), "pair mismatch " + key)
        for v, x in zip(vectors, (h, w, hb, wb, h - hb, w - wb)):
            v[cell][donor].append(x)
        saved += int(w > wb)
        lost += int(w < wb)
        ratios.append(t / tb)
    require(set(vectors[0]) == set(CELLS), "missing a hard cell")
    ah, aw, bh, bw, dh, dw = map(cells_for, vectors)

    def stats(name, h, w):
        return {"arm": name, "hp": balanced(h), "win_percent": 100 * balanced(w),
                "wins": sum(row[3] for row in arms[name].values()),
                "seconds": sum(row[4] for row in arms[name].values())}
    left, right = stats(a, ah, aw), stats(b, bh, bw)
    return {"n": len(ratios), "A": left, "B": right,
            "delta_hp": balanced(dh), "delta_win_pp": 100 * balanced(dw),
            "rescues": saved, "reversals": lost,
            "total_seconds_ratio_A_over_B": left["seconds"] / right["seconds"],
            "max_fight_seconds_ratio_A_over_B": max(ratios),
            "cell_delta_hp": {c: st.fmean(dh[c].values()) for c in CELLS},
            "paired_donor_bootstrap": paired_ci(dh, dw, count, seed)}


def moments(data):
    # One frozen model, one continuation contract, independent conditional futures.
    records = {}
    for r in data:
        key = r["state"]
        tag = (r["donor"], r["cell"], number(r["mu"]), number(r["var"]))
        require(tag[-1] >= 0, "negative predicted variance")
        ref, obs = records.setdefault(key, (tag, {}))
        require(tag == ref, "state, policy or prediction not fixed " + key)
        require(r["world"] not in obs, "reused world in state " + key)
        obs[r["world"]] = terminal(r)
    require(records, "no states")
    result = []
    for key, ((donor, cell, mu, v), obs) in records.items():
        ys = [x[0] for x in obs.values()]
        require(len(ys) >= 2, "at least two different futures for " + key)
        var = st.variance(ys)
        result.append(dict(state=key, donor=donor, cell=cell, n=len(ys),
                           deaths=sum(1 - w for _, w in obs.values()),
                           mean_obs=st.fmean(ys), var_obs=var, mean_pred=mu, var_pred=v,
                           corrected_mse=(st.fmean(ys)-mu)**2-var/len(ys),
                           var_squared_error=(v-var)**2))
    return {"n_states": len(result), "n_donors": len(set(x["donor"] for x in result)),
            "descriptive_unweighted_state_means":
                {k: st.fmean(x[k] for x in result) for k in ("mean_obs", "var_obs",
                 "mean_pred", "var_pred", "corrected_mse", "var_squared_error")},
            "rows": result}


def self_test():
    def reject(f):
        try:
            f()
        except ValueError:
            return
        raise AssertionError("invalid case was accepted")
    require(mix([(.2, 0, 0), (.8, 50, 0)]) == mix([(.5, 20, 0), (.5, 60, 0)])
            == (40, 400), "same moments, unequal mortality")
    require(mix([(.5, 2, 4), (.5, 10, 16)]) == (6, 26), "total variance")
    reject(lambda: mix([(.95, 2, 0)]))
    base = dict(state="s", donor="d", cell=CELLS[0], mu="6", var="22", win="1")
    x = [dict(base, world="w0", hp="2"), dict(base, world="w1", hp="10")]
    m = moments(x)["rows"][0]
    require(m["var_obs"] == 32 and m["corrected_mse"] == -16, "unbiased diagnostic")
    reject(lambda: moments(x[:1]))
    reject(lambda: moments(x + x))
    reject(lambda: moments([x[0], dict(x[1], var="7")]))
    reject(lambda: moments([x[0], dict(x[1], win="0")]))
    data = []
    # First cell has donor differences (0,4) and (6). Donor mean 4. Other cells zero.
    for i, (cell, donor, diff) in enumerate([(CELLS[0], "a", 0), (CELLS[0], "a", 4),
                   (CELLS[0], "b", 6)] + [(c, "a", 0) for c in CELLS[1:]]):
        for name in ("A", "B"):
            data.append(dict(method=name, id=str(i), donor=donor, cell=cell, win="1",
                             hp=str(5 + diff * (name == "A")), seconds="1"))
    res = battles(data, "A", "B", 200, 10)
    require(res["delta_hp"] == 1 and res["rescues"] == 0, "weighting")
    reject(lambda: battles(data[:-1], "A", "B", 10, 1))
    reject(lambda: battles(data + data[:1], "A", "B", 10, 1))
    return {"self_test": "passed", "zero_deaths_if_p001_n64": 0.999**64,
            "n_for_95pct_at_least_one": math.ceil(math.log(.05)/math.log(.999))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    opts = p.add_mutually_exclusive_group(required=True)
    opts.add_argument("--self-test", action="store_true")
    opts.add_argument("--battles", metavar="CSV")
    opts.add_argument("--moments", metavar="CSV")
    p.add_argument("--a", default="Plan-Leaf")
    p.add_argument("--b", default="Plan")
    p.add_argument("--resamples", type=int, default=10000)
    p.add_argument("--seed", type=int, default=11021)
    a = p.parse_args()
    if a.self_test:
        out = self_test()
    elif a.battles:
        data = rows(a.battles, "id cell donor method hp win seconds".split())
        out = battles(data, a.a, a.b, a.resamples, a.seed)
    else:
        out = moments(rows(a.moments, "state donor cell world mu var hp win".split()))
    print(json.dumps(out, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

