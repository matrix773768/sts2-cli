"""NumPy forward lambda returns for COMBAT-TRAIN-1. No simulator or model imports.

Call prepare once per immutable packed training pool. The caller establishes
split, policy, battle identity and chronology via Dataset.chain on each fight.
All indices below are LOCAL to the packed complete chains. An output row is
a signed loss H_i-G_i. The frozen prediction supplied here is terminal HP,
i.e. H_j minus the network's predicted damage at the successor boundary j.
"""
from dataclasses import dataclass
import numpy as np


def _index(x):
    a = np.asarray(x)
    if a.ndim != 1 or a.dtype.kind not in "iu":
        raise ValueError("expected a one-dimensional integer array")
    if a.dtype.kind == "u" and a.size and int(a.max()) > np.iinfo(np.int64).max:
        raise ValueError("overflow")
    return a.astype(np.int64, copy=False)


@dataclass(frozen=True)
class Pool:
    h: np.ndarray
    y: np.ndarray
    end: np.ndarray  # inclusive terminal boundary for each row


def prepare(h, y, next_id, battle):
    h, y = (np.array(x, dtype=np.float64, copy=True) for x in (h, y))
    nxt, b = _index(next_id), _index(battle)
    n = len(nxt)
    if not n or not (h.shape == y.shape == b.shape == (n,)):
        raise ValueError("invalid pool dimensions")
    if not (np.isfinite(h).all() and np.isfinite(y).all() and
            (h > 0).all() and (y >= 0).all()):
        raise ValueError("invalid HP")
    last = np.r_[b[:-1] != b[1:], True]
    ends = np.flatnonzero(last)
    if len(np.unique(b[ends])) != len(ends):
        raise ValueError("noncontiguous battle")
    if not np.array_equal(nxt, np.where(last, -1, np.arange(n) + 1)):
        raise ValueError("gap, truncation, cross-battle or invalid next")
    end = np.repeat(ends, np.diff(np.r_[-1, ends]))
    if not np.array_equal(y, y[end]):
        raise ValueError("inconsistent fight result")
    for a in (h, y, end):
        a.flags.writeable = False
    return Pool(h, y, end)


@dataclass(frozen=True)
class Plan:
    rows: np.ndarray
    predict: np.ndarray
    levels: tuple


def plan(pool, rows=None):
    """One plan per 256-update block, or cache plan(pool) for the full pool.

    predict is the unique set of successors needed for ALL suffixes, including
    unsampled intermediate steps. rows may repeat, in arbitrary draw order.
    """
    n = len(pool.h)
    ix = np.arange(n) if rows is None else _index(rows).copy()
    if not len(ix) or ix.min() < 0 or ix.max() >= n:
        raise ValueError("empty block or invalid local row")
    if rows is None:
        needed = np.arange(n)
    else:
        # Union of all inclusive intervals [ix, end[ix]].
        delta = np.bincount(ix, minlength=n+1) - np.bincount(pool.end[ix]+1, minlength=n+1)
        needed = np.flatnonzero(np.cumsum(delta[:-1]) > 0)
    d = pool.end[needed] - needed
    order = np.argsort(d, kind="stable")
    offsets = np.cumsum(np.bincount(d))
    levels = tuple(needed[order[a:b]] for a, b in zip(offsets[:-1], offsets[1:]))
    return Plan(ix, needed[d > 0] + 1, levels)


def compute(pool, work, frozen_y, lam=0.7):
    """Pass predictions in work.predict order. Output follows work.rows order."""
    w = np.asarray(frozen_y, dtype=np.float64)
    if not 0 <= lam <= 1 or w.shape != work.predict.shape or not np.isfinite(w).all():
        raise ValueError("bad lambda or prediction")
    g = pool.y.copy()
    if lam != 1.0:
        # Each needed nonterminal has one unique successor in the same fight.
        g[work.predict - 1] = (1.0 - lam) * w
        for level in work.levels:  # one step from terminal, then two, ...
            g[level] += lam * g[level + 1]
    out = pool.h[work.rows] - g[work.rows]
    if not np.isfinite(out).all():
        raise FloatingPointError("nonfinite targets")
    return out


def _self_test(reference=None):
    rng = np.random.default_rng(20261218)
    checks = 0
    for lengths in ([1], [1, 3, 1, 5, 2], [257, 1, 5], rng.integers(1, 18, 500)):
        b = np.repeat(np.arange(len(lengths)), lengths)
        n = len(b)
        last = np.r_[b[:-1] != b[1:], True]
        nxt = np.where(last, -1, np.arange(n) + 1)
        h = rng.integers(1, 130, n)
        y = rng.integers(0, 125, len(lengths))[b]
        y[b == 0] = 0
        w = rng.normal(40, 50, n)
        pool = prepare(h, y, nxt, b)
        for rows in (None, np.flatnonzero(last), np.array([0, 0, n-1]),
                     rng.integers(0, n, 77)):
            p = plan(pool, rows)
            for lam in (0., 0.7, 1.):
                g = y.astype(float)
                for i in reversed(range(n)):
                    j = nxt[i]
                    if j != -1:
                        g[i] = (1-lam)*w[j] + lam*g[j]
                ref = h-g
                if reference is not None:
                    ref = reference(h, y, nxt, w, lam)
                got = compute(pool, p, w[p.predict], lam)
                np.testing.assert_allclose(got, ref[p.rows], rtol=0, atol=1e-10)
                checks += 1
    for bad in ([1, 2, -1], [-1, -1, -1], [-2, -1, -1], [1, -1, 3]):
        try:
            prepare([7, 4, 5], [0]*3, bad, [1, 1, 2])
        except ValueError:
            checks += 1
        else:
            raise AssertionError("accepted a broken chain")
    print("passed", checks, "checks")


if __name__ == "__main__":
    _self_test()
