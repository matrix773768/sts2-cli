"""RP10 offline reference, Python 3.10+. No engine calls or training.

One call to evaluate_root is one world/menu window/enemy/model seed.
Keys are tuples of zero-based actions; 3 is skip. Values are mean HP losses.
The caller must verify native branch identity, fold isolation and FULL receipts.
Only pass prefix tables when constructed independently of future rewards.
"""
from itertools import product
from math import isfinite, fsum
from statistics import fmean

ACTIONS = range(4)
LEAVES = tuple(product(ACTIONS, repeat=3))
PREFIXES = tuple(p for d in (1, 2) for p in product(ACTIONS, repeat=d))
NODES = PREFIXES + LEAVES


def validate(values, expected):
    if set(values) != set(expected):
        raise ValueError("Incomplete or unexpected sequence set")
    if any(type(x) not in (int, float) or not isfinite(x) for x in values.values()):
        raise ValueError("Expected finite numeric losses")


def tree(leaves, prefixes=None, *, skip_equivalence_verified=False):
    """Construct a complete tree. Padding is opt-in and requires external proof."""
    validate(leaves, LEAVES)
    if prefixes is None:
        if not skip_equivalence_verified:
            raise ValueError("Supply 20 prefix scores or prove skip equivalence")
        prefixes = {p: leaves[p + (3,) * (3 - len(p))] for p in PREFIXES}
    validate(prefixes, PREFIXES)
    return {**prefixes, **leaves}


def select(scores, depth):
    """Rolling lookahead with lexicographic tie-breaking and a fixed horizon."""
    validate(scores, NODES)
    if depth not in (1, 2, 3):
        raise ValueError("Depth must be 1, 2, or 3")
    prefix = ()
    for remaining in (3, 2, 1):
        horizon = min(depth, remaining)
        options = (prefix + tail for tail in product(ACTIONS, repeat=horizon))
        best = min(options, key=lambda s: (scores[s], s))
        if horizon == remaining:
            return best
        prefix = best[:len(prefix) + 1]
    raise AssertionError("Unreachable")


def evaluate_root(model, fold_a, fold_b, history):
    """Score a frozen model and two cross-fitted measurement policies.

    fold_a and fold_b contain NORMAL full-HP scores. No confirmation score
    participates in its own measured selection. All values are in normal HP
    except model_scores and model_root_minima, which are in model units.
    """
    for data in (model, fold_a, fold_b):
        validate(data, NODES)
    if history not in LEAVES:
        raise ValueError("Invalid logged sequence")
    picks = {f"D{d}": select(model, d) for d in (1, 2, 3)}
    picks["history"] = history
    losses = {k: fmean([fold_a[s], fold_b[s]]) for k, s in picks.items()}
    losses["uniform"] = fmean(fmean(t[s] for s in LEAVES) for t in (fold_a, fold_b))
    directions = []
    for discovery, test in ((fold_a, fold_b), (fold_b, fold_a)):
        g, x = select(discovery, 1), select(discovery, 3)
        directions.append(dict(greedy=g, exhaustive=x, greedy_hp=test[g],
                               exhaustive_hp=test[x], gain=test[g]-test[x],
                               exhaustive_ties=sum(discovery[s] == discovery[x] for s in LEAVES)))
    measured = fmean(d["gain"] for d in directions)
    model_gain = losses["D1"] - losses["D3"]
    conditional = [min(model[s] for s in LEAVES if s[0] == a) for a in ACTIONS]
    return dict(picks=picks, normal_hp=losses, model_gain=model_gain,
                vs_history=losses["history"]-losses["D3"],
                model_scores=[model[picks[f"D{d}"]] for d in (1, 2, 3)],
                model_root_minima=conditional,
                measurement_crossfit=directions, measured_gain=measured,
                measured_vs_model=losses["D3"]-fmean(d["exhaustive_hp"] for d in directions),
                first_changed=picks["D1"][0] != picks["D3"][0],
                model_exhaustive_ties=sum(model[s] == model[picks["D3"]] for s in LEAVES))


def self_test():
    assert len(LEAVES) == 64 and len(NODES) == 84
    scores = {s: 50 - 5 * (s[0] == 0) - 3 * (s[1] == 1) - 2 * (s[2] == 2)
              for s in LEAVES}
    def padded(data):
        return tree(data, skip_equivalence_verified=True)
    base = padded(scores)
    assert all(select(base, d) == (0, 1, 2) for d in (1, 2, 3))
    sy = padded({**scores, (1, 0, 1): 5})
    assert select(sy, 1) == select(sy, 2) == (0, 1, 2)
    assert select(sy, 3) == (1, 0, 1)
    assert evaluate_root(sy, sy, sy, (0, 1, 2))["model_gain"] == 35
    assert select(padded({s: 1 for s in LEAVES}), 3) == (0, 0, 0)
    assert select(padded({s: sum(a != 3 for a in s) for s in LEAVES}), 1) == (3, 3, 3)
    other = padded({**scores, (2, 2, 2): 4})
    cross = evaluate_root(sy, sy, other, (3, 3, 3))
    assert cross["measured_gain"] == -9
    assert cross["measured_gain"] == evaluate_root(sy, other, sy, (3, 3, 3))["measured_gain"]
    assert cross["model_gain"] == 12.5
    assert tree(scores, {s: base[s] for s in PREFIXES}) == base
    for call in (lambda: tree(scores), lambda: padded({}), lambda: select(base, 0),
                 lambda: padded({**scores, (0, 0, 0): float("nan")})):
        try:
            call()
        except ValueError:
            continue
        raise AssertionError("Invalid input was accepted")
    print("RP10 reference self-test passed")


if __name__ == "__main__":
    self_test()
