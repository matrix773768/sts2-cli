"""GRM-BRIDGE-1 reference checks. Python 3.10+, no game dependencies."""
import argparse
import csv
import itertools
import json
import math
import random
from fractions import Fraction
from collections import Counter

ARMS = ("L", "X", "Phi", "M")


def tail(n, k, draws, threshold):
    """P[>= threshold marked items] from a uniform size-draws subset."""
    if any(type(x) is not int for x in (n, k, draws, threshold)):
        raise TypeError("integers only")
    if not (0 <= k <= n and 0 <= draws <= n):
        raise ValueError("invalid uniform sample")
    lo = max(0, draws - n + k, threshold)
    hi = min(draws, k)
    return Fraction(sum(math.comb(k, i)*math.comb(n-k, draws-i)
                        for i in range(lo, hi+1)), math.comb(n, draws))


def mixed(a1, a0, s1, s0):
    """Matched interaction on a higher-is-better scale. Missing is unresolved."""
    if any(x is None for x in (a1, a0, s1, s0)):
        return None
    return (a1 - a0) - (s1 - s0)


def panel(path):
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f)
        if next(rows, None) != ["world", *ARMS]:
            raise ValueError("expected world,L,X,Phi,M")
        for row in rows:
            if len(row) != 5 or not row[0].strip() or row[0].strip() in out:
                raise ValueError("missing, duplicate or malformed world")
            if any(x not in ("0", "1", "?") for x in row[1:]):
                raise ValueError("only 0, 1 and ? allowed")
            out[row[0].strip()] = dict(zip(ARMS, row[1:]))
    if not out:
        raise ValueError("empty panel")
    return [out[w] for w in sorted(out)]


def score(rows, a, b, repeats=10000, seed=419):
    """World bootstrap. Each row must already be an independent paired world."""
    if not rows or repeats < 1 or a == b or a not in ARMS or b not in ARMS:
        raise ValueError("empty data or bad comparison")
    counts = Counter(r[a]+r[b] for r in rows)
    if any(s not in ("00","01","10","11","?0","?1","0?","1?","??") for s in counts):
        raise ValueError("invalid outcome")
    lo = sum(int(r[a].replace("?","0"))-int(r[b].replace("?","1")) for r in rows)
    hi = sum(int(r[a].replace("?","1"))-int(r[b].replace("?","0")) for r in rows)
    good = counts["10"]
    bad = counts["01"]
    n = good + bad + counts["00"] + counts["11"]
    result = dict(arms=[a,b], allocated=len(rows), complete=n,
                  rescued=good, lost=bad, both_won=counts["11"], both_lost=counts["00"],
                  unresolved=len(rows)-n, all_bounds_pp=[100*lo/len(rows),100*hi/len(rows)],
                  diff_pp=None, paired_bootstrap95_pp=None)
    if n:
        result["diff_pp"] = 100*(good-bad)/n
        rng = random.Random(seed)
        cum = [bad, n-good, n]
        dist = sorted(100*sum(rng.choices((-1,0,1),cum_weights=cum,k=n))/n
                      for _ in range(repeats))
        result["paired_bootstrap95_pp"] = [dist[int((repeats-1)*q)] for q in (.025,.975)]
    return result


def tests():
    import tempfile
    from pathlib import Path
    checks = 0
    for n in range(9):
        for d in range(n+1):
            seq = list(itertools.combinations(range(n), d))
            for k in range(n+1):
                hits = [sum(x < k for x in row) for row in seq]
                for t in range(-1, d+2):
                    assert tail(n,k,d,t) == Fraction(sum(h>=t for h in hits),len(seq))
                    checks += 1
    for args in [(-1,0,0,0),(2,3,1,1),(3,2,4,1),(3,1,0.5,1)]:
        try:
            tail(*args)
        except (TypeError, ValueError):
            continue
        raise AssertionError(args)
    assert mixed(15,12,14,12) == 1
    assert mixed(3,0,None,1) is None
    with tempfile.TemporaryDirectory() as d:
        f = Path(d)/"test.csv"
        raw = "world,L,X,Phi,M\na,0,0,0,1\nb,0,1,0,0\nc,0,1,1,?\nd,0,?,1,1\n"
        f.write_text(raw,encoding="utf8")
        rows = panel(f)
        m = score(rows,"M","X",1000)
        assert m["diff_pp"] == 0 and m["all_bounds_pp"] == [-25,25]
        assert m["complete"] == 2 and m["rescued"] == m["lost"] == 1
        assert m == score(rows[::-1],"M","X",1000)
        assert score(rows[2:],"M","X",1)["diff_pp"] is None
        assert score(rows[:1],"M","X",50)["paired_bootstrap95_pp"] == [100,100]
        for extra in ["a,0,1,1,0","e,,1,0,0","f,0,1,0,2","g,1,1"]:
            f.write_text(raw+extra+"\n",encoding="utf8")
            try:
                panel(f)
            except ValueError:
                continue
            raise AssertionError(extra)
    print("PASS",checks,"exact finite-set comparisons + interaction and paired scoring checks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--test",action="store_true")
    mode.add_argument("--panel",metavar="CSV")
    args = parser.parse_args()
    if args.test:
        if not __debug__:
            raise RuntimeError("run without -O")
        tests()
    else:
        worlds = panel(args.panel)
        print(json.dumps([score(worlds,a,b) for a,b in
                          [("M","X"),("M","L"),("Phi","X")]],indent=2))

