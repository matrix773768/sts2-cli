"""Frozen P2 deployment. No seed, reward preview, encounter list or neural model."""

from functools import lru_cache
from pathlib import Path
import gzip
import hashlib
import json

import numpy as np
from .encounters import Pools

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "experiments" / "outer-route-1" / "results"
TABLE_HASH = "db33c098586bd2278372c186aa67d3a3fdd196d77ec7681a03478222440555c8"
TAGS_HASH = "aefb77930a99a33d6bbaef11848af1a2a9edb98bb5ebf81b6741f3ab1405703d"
GRID = (
    (.025, .10, .21, .34, .46, .58, .69, .79, .895, 1.),
    (0., 1., 2.), (50., 140., 220.), (.70, .85, 1., 1.18, 1.40),
)
HP, POT, GOLD, RATE = [v.reshape(-1) for v in np.meshgrid(*GRID, indexing="ij")]
STRIDES = np.array([45, 15, 5, 1], dtype=np.intp)


def checked(path, sha):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(f"P2 asset digest mismatch: {path.name}")
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def split(h, p, g, r):
    """Shared uniform rounding preserves each clamped marginal, with at most five outcomes."""
    coords = np.stack([np.interp(x, grid, np.arange(len(grid)))
                       for x, grid in zip(np.broadcast_arrays(h, p, g, r), GRID)], axis=-1)
    lower = np.floor(coords).astype(np.intp)
    frac = coords - lower
    order = np.argsort(-frac, axis=-1, kind="stable")
    cuts = np.take_along_axis(frac, order, axis=-1)
    base = np.sum(lower * STRIDES, axis=-1, keepdims=True)
    upper = base + np.cumsum((cuts > 0) * STRIDES[order], axis=-1)
    return np.concatenate([base, upper], axis=-1), -np.diff(cuts, axis=-1, prepend=1., append=0.)


def evaluate(value, hp, potions, gold, rate):
    indices, mass = split(hp, potions, gold, rate)
    return float((mass * value[indices]).sum())


def grow(rate, gain, center):
    return np.clip(rate * np.exp(-.09 * (gain - center)), .70, 1.40)


def terminal(act, cap):
    if act == 2:
        return np.ones_like(HP)
    hp = HP * cap
    restored = (hp + np.floor(.8 * (cap - hp) + 1e-9)) / cap
    return np.exp(-1.6 * (RATE - 1.)) * (.7 + .3 * restored)


class P2:
    """Public choices for a single world. Call begin() before each new opening."""

    def __init__(self):
        table = checked(DATA / "updated.json.gz", TABLE_HASH)
        if table["mode"] != "updated" or table["tail"] != [.5, .35, .15]:
            raise ValueError("unexpected P2 transitions")
        self.table = table["tables"]
        self.pools = Pools(self.table, checked(DATA / "tags.json", TAGS_HASH)["tags"])
        self.begin()

    def begin(self):
        self.arrived = None
        self.laws = {}

    def _enemy(self, region, phase, kind, enemy, belt):
        key = (region, phase, kind, enemy, belt)
        if key not in self.laws:
            panel = self.table[region + str(phase)]
            cells = panel["laws"][kind][enemy]["cells"]
            if kind == "Shop":
                cell = np.searchsorted([100., 180.], GOLD, side="right")
            else:
                cell = 2 * np.searchsorted([.5, .8], HP, side="right") + (POT >= 1)
            # Missing probability mass represents terminal death.
            live = (1. - np.asarray([v[1] for v in cells])[cell]) ** RATE
            loss, dp, dg, gain = np.asarray([v[2] for v in cells])[cell].transpose(2, 0, 1)
            health = HP[:, None] - np.maximum(loss, 0) * RATE[:, None] - np.minimum(loss, 0)
            rate = RATE[:, None] if kind == "Boss" else grow(RATE[:, None], gain, panel["center"])
            indices, probs = split(health, np.clip(POT[:, None] + dp, 0, belt),
                                   np.maximum(0, GOLD[:, None] + dg), rate)
            mass = live[:, None] * np.array([.5, .35, .15])
            self.laws[key] = (indices.reshape(len(HP), -1), (probs * mass[:, :, None]).reshape(len(HP), -1))
        return self.laws[key]

    def _camp_node(self, nodes, state):
        # A discarded node can still occupy exactly the same coordinates.
        matches = [i for i, (pos, kind, _) in enumerate(nodes)
                   if kind == "RestSite" and pos == state["pos"]]
        if len(matches) == 1:
            return matches[0]
        live = [i for i in matches if nodes[i][2]]
        if self.arrived and self.arrived[0] == state["act"] and self.arrived[1] in live:
            return self.arrived[1]
        only, = live
        return only

    def _scores(self, q, camp):
        state, nodes = q["public"], q["nodes"]
        options = q["decision"]["candidates"]
        act, cap = state["act"], state["max"]
        pots, gold = len(state["potions"]), state["gold"]
        region = "Hive" if act == 2 else state["region"]
        pools = self.pools.mixture(state, q["seen"])
        left = len(pools["Weak"])
        finish = terminal(act, cap)

        @lru_cache(None)
        def actions(phase, kind, mix):
            panel = self.table[region + str(phase)]
            if kind == "RestSite":
                return [split(HP + amount, POT, GOLD, grow(RATE, gain, panel["center"]))
                        for amount, gain in ((int(.30 * cap) / cap, 0.), (0., .55))]
            if mix is None:
                name = q["boss"] if kind == "Boss" else kind
                mix = ((name, 1.),)
            weights = np.array([w for _, w in mix])
            weights /= weights.sum()
            indices, probs = [], []
            for (enemy, _), weight in zip(mix, weights):
                i, m = self._enemy(region, phase, kind, enemy, state["belt"])
                indices.append(i)
                probs.append(m * weight)
            mass = np.concatenate(probs, axis=1)
            if not np.isfinite(mass).all() or (mass < 0).any() or (mass.sum(axis=1) > 1 + 1e-10).any():
                raise ArithmeticError("P2 transition probabilities")
            return [(np.concatenate(indices, axis=1), mass)]

        @lru_cache(None)
        def value(node, monsters, elites):
            (_, y), kind, children = nodes[node]
            if bool(children) == (kind == "Boss"):
                raise ValueError("invalid public map leaf")
            mix = None
            if kind == "Monster":
                kind = "Weak" if monsters < left else "Normal"
                mix = pools[kind][monsters if kind == "Weak" else monsters - left]
                monsters += 1
            elif kind == "Elite":
                mix = pools[kind][elites]
                elites += 1
            # Choose the next edge after observing the current room. P2 uses beta=1.
            future = np.maximum.reduce([value(j, monsters, elites) for j in children]) if children else finish
            return np.stack([(mass * future[indices]).sum(axis=1)
                             for indices, mass in actions(int(y > 8), kind, mix)]).max(axis=0)

        try:
            if camp:
                node = self._camp_node(nodes, state)
                future = np.stack([value(j, 0, 0) for j in nodes[node][2]]).max(axis=0)
                phase = int(state["floor"] > (8 if act == 1 else 24))
                center = self.table[region + str(phase)]["center"]
                return [evaluate(future, x["projection"]["hp"] / cap, pots, gold,
                                 grow(1., 0. if x["projection"]["hp"] > state["hp"] else .55, center))
                        for x in options]
            return [evaluate(value(x["node"], 0, 0), state["hp"] / cap, pots, gold, 1.) for x in options]
        finally:
            actions.cache_clear()
            value.cache_clear()

    def decide(self, q):
        d, state = q["decision"], q["public"]
        kind, base = d["kind"], d["base"]
        opts = d["candidates"]
        ids = [opt["id"] for opt in opts]
        if kind not in ("route", "rest") or state["act"] not in (1, 2):
            raise ValueError("unexpected P2 scope")
        if base not in ids or len(set(ids)) != len(ids) or any(
                x["id"] == q["mask"] or not 0 <= x["id"] < len(q["legal"])
                or q["legal"][x["id"]] != x["action"] for x in opts):
            raise ValueError("illegal P2 menu")
        meta = dict(step=q["step"], kind=kind, base=base, choice=base)
        camp = kind == "rest"

        def done(choice, reason):
            if not camp:
                self.arrived = (state["act"], opts[ids.index(choice)]["node"])
            meta.update(choice=choice, reason=reason)
            return choice, meta

        if q["after"]:
            return done(base, "after")
        if len(opts) < 2:
            return done(base, "single")
        if camp:
            if state["hp"] == state["max"]:
                return done(base, "full")
            if len(opts) != 2 or not all(x["projection"] for x in opts):
                return done(base, "unsupported")
            if sum(x["projection"]["hp"] > state["hp"] for x in opts) != 1:
                return done(base, "no-heal")
        if not q["boss"]:
            return done(base, "no-visible-boss")
        scores = self._scores(q, camp)
        if not np.isfinite(scores).all():
            raise ArithmeticError("invalid P2 score")
        meta["scores"] = scores
        winners = [i for i, score in zip(ids, scores) if score == max(scores)]
        return done(base if base in winners else winners[0], "planned")
