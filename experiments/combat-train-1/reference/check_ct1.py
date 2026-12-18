"""Run from an unpacked kit. Optionally pass the repository's targets.py."""
from pathlib import Path
import importlib.util
import sys
import numpy as np
import ct1_returns as t


def check(reference):
    t._self_test(reference)
    rng = np.random.default_rng(20261218)
    n, m = 246377, 63096
    lengths = 1+rng.multinomial(n-m, np.full(m, 1/m))
    b = np.repeat(np.arange(m), lengths)
    nxt = np.where(np.r_[np.diff(b) != 0, True], -1, np.arange(n)+1)
    h = rng.integers(1, 150, n)
    w = rng.normal(40, 45, n)
    y = rng.integers(0, 105, m)[b]
    pool = t.prepare(h, y, nxt, b)
    full = t.plan(pool)
    v = t.compute(pool, full, w[full.predict])
    if reference is not None:
        truth = reference(h, y, nxt, w, .70)
        np.testing.assert_allclose(v, truth, rtol=0, atol=1e-10)
        print("full vs repo max error", np.max(np.abs(v-truth)))
    else:
        truth = v
    rows = rng.integers(0, n, 256*160)
    block = t.plan(pool, rows)
    part = t.compute(pool, block, w[block.predict])
    np.testing.assert_allclose(part, truth[rows], rtol=0, atol=1e-10)
    print("synthetic block max error", np.max(np.abs(part-truth[rows])))
    print("synthetic only, no local combat data used")


if __name__ == "__main__":
    ref = None
    if len(sys.argv) == 2:
        s = importlib.util.spec_from_file_location("reference", Path(sys.argv[1]))
        module = importlib.util.module_from_spec(s)
        s.loader.exec_module(module)
        ref = module.returns
    elif len(sys.argv) > 2:
        raise SystemExit("usage: python -B check_ct1.py [path/to/targets.py]")
    check(ref)
