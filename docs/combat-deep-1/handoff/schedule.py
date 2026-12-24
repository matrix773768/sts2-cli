"""Offline accounting for one comparable set of equally weighted D2 trials.
This module has no game state access. Candidate order is D1 order.
"""
import json
import math
import sys


def select(order, protected, read, mode="race", k0=2, k=8, keep=None):
    ids = tuple(order)
    n = len(ids)
    if (not n or any(not isinstance(i, str) or not i for i in ids)
            or len(set(ids)) != n or isinstance(protected, str)):
        raise ValueError("invalid candidate IDs")
    must = set(protected)
    if not must or not must.issubset(ids):
        raise ValueError("include the parent choice in protected")
    if not (type(k0) is int and type(k) is int and 0 < k0 <= k):
        raise ValueError("invalid budgets")
    r = min(n, max(2, len(must), (n + 4) // 5)) if keep is None else keep
    if type(r) is not int or not len(must) <= r <= n:
        raise ValueError("invalid survivor count")
    q = n * k0 + r * (k - k0)
    if mode not in ("top", "race", "sync"):
        raise ValueError("invalid mode")
    scores = {i: [] for i in ids}
    seen = []

    def extend(pool, target):
        for j in range(target):
            for i in pool:
                if len(scores[i]) > j:
                    continue
                v = read(i, j)
                if type(v) not in (int, float) or not math.isfinite(v):
                    raise ValueError("invalid condition score")
                scores[i].append(v)
                seen.append([i, j])

    def mean(i):
        return math.fsum(scores[i]) / len(scores[i])

    def leading(pool, count):
        # A common baseline on identical keys cancels in a mean-difference rank.
        # Pre-order breaks ties. A protected ID is not a terminal proof.
        chosen = set(must)
        for i in pool:
            if len(chosen) == count:
                break
            chosen.add(i)
        return [i for i in ids if i in chosen]

    if mode == "race":
        extend(ids, k0)
        final = leading(sorted(ids, key=mean, reverse=True), r)
    elif mode == "top":
        final = leading(ids, q // k)
    else:
        final = list(ids)
    extend(final, k)
    best = max(final, key=mean)
    return dict(choice=best, finalists=final, calls=len(seen), race_budget=q,
                means={i: mean(i) for i in final}, trace=seen)


def replay(row):
    ids, p, values = row["order"], row["protected"], row["values"]
    if (not isinstance(ids, list) or not isinstance(p, list) or not p
            or not ids or p[0] not in ids or not isinstance(values, dict)):
        raise ValueError("invalid input")
    # Parent first for exact ties, then D1 order. Top still protects parent.
    if ids.count(p[0]) != 1:
        raise ValueError("parent duplicated")
    ids = [p[0]] + [i for i in ids if i != p[0]]
    opts = {key: row[key] for key in ("k0", "k", "keep") if key in row}
    def read(i, j):
        return values[i][j]
    return {m: select(ids, p, read, m, **opts) for m in ("race", "top", "sync")}


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                print(json.dumps(replay(json.loads(line)), ensure_ascii=False,
                                 allow_nan=False))
