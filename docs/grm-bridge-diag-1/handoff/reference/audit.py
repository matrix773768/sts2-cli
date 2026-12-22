"""Offline BRIDGE-1 checks. No game engine or external model needed."""
import argparse
from collections import Counter
import csv
import json
import numpy as np


def fingerprint(x):
    return json.dumps(x, separators=(",", ":"))


def parts(x):
    yield x
    if len(x) == 3:
        yield from parts(x[1])
        yield from parts(x[2])
    elif len(x) != 5:
        raise ValueError("bad program")


def catalogue(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    ast = [json.loads(r["formula"]) for r in rows]
    ids = [int(r["index"]) for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate index")
    leaves, subtrees, predicates, fields = (Counter() for _ in range(4))
    inversions = []
    for i, x in enumerate(ast):
        nodes = list(parts(x))
        leaves.update({fingerprint(p) for p in nodes if len(p) == 5})
        subtrees.update({fingerprint(p) for p in nodes if len(p) == 3})
        predicates.update({p[1] for p in nodes if len(p) == 5})
        fields.update({p[2] for p in nodes if len(p) == 5})
        if x[0] == "sub":
            for j in range(i):
                if ast[j] == ["sub", x[2], x[1]]:
                    inversions.append([ids[j], ids[i]])
    def top(c):
        return sorted(c.items(), key=lambda t: (-t[1], t[0]))[:4]
    return dict(n=len(rows), sign_pairs=inversions, predicates=predicates,
                fields=fields, top_leaves=top(leaves), top_subtrees=top(subtrees))


def fold_reference(x, w, y, fold, shared=False):
    """Finite arrays already transformed. Each w column is a separate candidate.
    shared=True reproduces the parent residual sharing for diagnosis only.
    This does not implement missingness, adaptive library selection or preprocessing.
    """
    x, w, y = (np.asarray(a, dtype=float) for a in (x, w, y))
    fold = np.asarray(fold)
    if (x.ndim != 2 or w.ndim != 2 or y.shape != (len(x),) or
        w.shape[0] != len(x) or fold.shape != y.shape or len(np.unique(fold)) < 2):
        raise ValueError("dimensions or folds")
    if not all(np.isfinite(a).all() for a in (x,w,y,fold)):
        raise ValueError("requires finite inputs")
    base = np.empty_like(y)
    increment = np.empty_like(w)
    cache = []
    for k in np.unique(fold):
        te = fold == k
        tr = ~te
        g = np.linalg.solve(x[tr].T @ x[tr] + 12*np.eye(x.shape[1]), x[tr].T)
        pred = x @ (g @ y[tr])
        base[te] = pred[te]
        cache.append((tr, te, g, y[tr]-pred[tr]))
    for tr, te, g, local_resid in cache:
        target = (y-base)[tr] if shared else local_resid
        z = w - x @ (g @ w[tr])
        beta = (z[tr].T @ target)/((z[tr]**2).sum(axis=0)+18)
        increment[te] = z[te]*beta
    return base, increment


def selftest():
    rng = np.random.default_rng(110)
    n = 512
    x = np.c_[np.ones(4*n),rng.normal(size=(4*n,36))]
    w = rng.normal(size=(4*n,40))
    y = rng.integers(0,2,size=n*4).astype(float)
    part = (rng.permutation(n)%4).repeat(4)
    maxima = []
    for shared in (True,False):
        base, inc = fold_reference(x,w,y,part,shared)
        maxerr = []
        for k in range(4):
            pick = part == k
            y2 = y.copy()
            y2[pick] = 1 - y2[pick]
            alt, diff = fold_reference(x,w,y2,part,shared)
            np.testing.assert_allclose(base[pick],alt[pick],atol=1e-12,rtol=0)
            maxerr.append(float(np.max(np.abs(inc[pick]-diff[pick]))))
        maxima.append(maxerr)
    if not min(maxima[0]) > 1e-9 or max(maxima[1]) > 1e-12:
        raise RuntimeError(maxima)
    return {"shared_max_by_fold":maxima[0],"isolated_max_by_fold":maxima[1]}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--catalogue")
    args = p.parse_args()
    print(json.dumps(selftest(), indent=2))
    if args.catalogue:
        print(json.dumps(catalogue(args.catalogue),indent=2,sort_keys=True))

