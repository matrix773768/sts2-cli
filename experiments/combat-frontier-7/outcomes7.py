"""Read-only, exact arithmetic cross-check using only the shipped CSVs.
Each rescue, reversal and win-win pair contributes to the original denominator.
Categories are realized outcomes, never selectors of evaluation cases."""
from csv import DictReader
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json

DOC = Path(__file__).resolve().parents[2] / "docs" / "combat-frontier-7"
PINS = json.loads((DOC / "REVIEWED.json").read_bytes())["files"]
CELLS = {"1Elite": 52, "1Boss": 51, "2Elite": 19, "2Boss": 35}
N = sum(CELLS.values())


def rows(name):
    path = DOC / (name + ".csv")
    key, = [p for p in PINS if p.endswith("/docs/combat-frontier-7/" + path.name)]
    assert sha256(path.read_bytes()).hexdigest() == PINS[key]
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from DictReader(f)


@lru_cache(None)
def fights(arm, seed):
    mode = arm if seed == 0 or arm in ("T", "P") else arm + str(seed)
    sheet = ("REPEAT_" if seed else "FIGHT_") + mode
    result = {}
    for r in rows(sheet):
        assert r["arm"] == mode and r["status"] == "verified"
        if r["cell"] not in CELLS:
            assert seed == 0
            continue
        key = r["cell"], r["donor"]
        assert key not in result and int(r["win"]) == (int(r["hp"]) > 0)
        identity = tuple(r[k] for k in ("id", "enc", "entry", "floor"))
        result[key] = identity, int(r["hp"]), int(r["drink"])
    assert len(result) == N and len({d for _, d in result}) == 52
    for cell, count in CELLS.items():
        assert sum(c == cell for c, d in result) == count
    return result


def check(row, n):
    a, b = row["arm"], row["base"]
    payout = [F(0) for _ in range(3)]
    drinks = [F(0) for _ in range(3)]
    wins = F(0)
    counts = [0] * 4
    raw = [0] * 3
    grouped = {c: {} for c in CELLS}
    for seed in range(n):
        x, y, anchor = fights(a, seed), fights(b, seed), fights("P", 0)
        assert x.keys() == y.keys() == anchor.keys()
        for (cell, donor), (ident, h, use) in x.items():
            key = cell, donor
            ident2, k, other = y[key]
            assert ident == ident2 == anchor[key][0]
            weight = F(1, 4 * n * CELLS[cell])
            value = (h - k) * weight
            part = (0 if h and not k else 1 if k and not h else 2 if h else 3)
            counts[part] += 1
            if part < 3:
                payout[part] += value
            else:
                assert value == 0
            units = (use > other) - (use < other) + 1
            drinks[units] += value
            raw[units] += 1
            wins += weight * ((h > 0) - (k > 0))
            group = grouped[cell]
            group[donor] = group.get(donor, 0) + h - k

    score = sum(payout)
    assert score == sum(drinks)
    assert sum(counts) == sum(raw) == N * n == int(row["n"])
    assert abs(score - float(row["gain"])) < 1e-10
    assert abs(wins - float(row["won"])) < 1e-10
    donors = {p for group in grouped.values() for p in group}
    assert len(donors) == int(row["donors"])
    removed = {}
    for d in donors:
        removed[d] = sum(F(sum(g.values()) - g.get(d, 0), 4*n*(len(g) - (d in g)))
                         for g in grouped.values())
    assert abs(removed[row["bestDonor"]] - float(row["noTop"])) < 1e-10
    print(n, a, b, *counts, *raw, *(f"{float(s):+.4f}" for s in
        [*payout, score, *drinks, min(removed.values()), max(removed.values())]))


if __name__ == "__main__":
    assert __debug__
    print("flows arm base rescued lost both neither less same more "
          "rescueHP lostHP bothHP totalHP lessHP sameHP moreHP dropMin dropMax")
    for count, source in [(1, "SCORES"), (5, "REPEAT_SCORES")]:
        for pair in rows(source):
            check(pair, count)
