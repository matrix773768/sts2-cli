"""Current-only candidate inputs and initial-to-future target semantics."""
from functools import lru_cache
from hashlib import sha256
import sys

import numpy as np
import torch

from ov_paths import HERE
from bv_features import Codec, slug
from enemy_features import registry
from infer_bv import Predictor
from model_bv import derived
from semantics import token

sys.path.append(str(HERE.with_name("ActOne")))
from features import ROOM, graph

HORIZONS = (1, 3, 5)
RESOURCE_SCALE = (100, 100, 250, 4)
KIND = ("fixed", "card", "route", "rest", "smith")
CONSTRUCTION_KEYS = ("deck", "relics", "potions", "potion_slots", "max", "gold", "belt", "region", "act",
                     "ascension", "hp", "monster_visits", "elite_visits", "boss")
PROJECTED_FIELDS = frozenset(("deck", "relics", "potions", "potion_slots", "max", "gold", "belt", "hp"))
MAP_DEPTH = 17
MAP_WIDTH = 2 * len(ROOM) + 3


@lru_cache(maxsize=1)
def query_lock():
    panel = []
    source = registry()
    for region in ("Overgrowth", "Underdocks"):
        for tier in ("Weak", "Normal", "Elite", "Boss"):
            ids = sorted(name for name, props in source.items()
                         if props["region"].lower() == region.lower() and props["tier"] == tier)
            ids.sort(key=lambda name: sha256(("outer2/query-panel/v1/" + name).encode()).digest())
            if tier != "Boss":
                ids = ids[:2]
            panel.extend((name, region, tier) for name in ids)
    return tuple(panel)


def query_ids(panel, s):
    allowed = "Weak" if s["monster_visits"] < 3 else "Normal"
    return [i for i, (name, region, tier) in enumerate(panel) if region == s["region"] and (
        tier == allowed or tier == "Elite" or (tier == "Boss" and name == s["boss"]))]


def compressed_graph(nodes, pos, moves):
    attrs, _ = graph(nodes, pos, moves)
    num = len(attrs)
    assert num <= MAP_DEPTH, (num, pos, moves)
    vals = np.zeros((MAP_DEPTH, MAP_WIDTH), np.float32)
    rooms = np.eye(len(ROOM) + 1, dtype=np.float32)[attrs[..., 0].astype(int)][..., 1:]
    vals[:num, :len(ROOM)] = rooms.sum(1) / 7
    vals[:num, len(ROOM):2 * len(ROOM)] = (rooms * attrs[..., 4:5]).sum(1)
    vals[:num, -3:] = (attrs[..., [1, 3, 6]] * attrs[..., 4:5]).sum(1)
    return vals


def public_build(value):
    return {name: value[name] for name in CONSTRUCTION_KEYS}


def normalized_resources(s):
    return np.asarray([s["hp"], s["max"], s["gold"], len(s["potions"])], np.float32) / RESOURCE_SCALE


def anchors(world):
    # Use the last public state before each actual Move after settling that room's
    # rewards. The collector terminates on the native Act-I Boss clear boundary.
    rows = world["rows"]
    maps = world["maps"][rows[0]["pre"]["map"]]
    terminal, = {pos[1] for pos, room, _ in maps if room == "Boss"}
    boundaries = {r["ov_pre"]["floor"]: r["ov_pre"] for r in rows
                  if r["menu"][r["action"]].startswith("Move {")}
    if world["status"] == "Boss1Clear":
        assert world["ov_end"]["floor"] == terminal
        boundaries[terminal] = world["ov_end"]
    floor = max(boundaries, default=0)
    assert set(boundaries) == set(range(floor + 1)) or not boundaries, tuple(boundaries)
    for r in rows:
        pre = r["ov_pre"]
        if pre["pos"] is not None:
            assert pre["pos"][1] == pre["floor"], pre
    return terminal, floor, boundaries


def root_floor(row):
    s = row["ov_pre"]
    # Out-of-combat potion use on the map happens after the current floor is
    # completed. Reward, event, and camp actions remain inside that floor.
    return max(0, s["floor"] - (s["phase"] != "MapChoice"))


def candidate_input(public, nodes, option, behavior, kind, f, total):
    build = public_build(public)
    projection = option.get("projection") or {}
    if projection.keys() - PROJECTED_FIELDS:
        raise ValueError("Projection may only change deterministic build and resource fields")
    next_build = build | projection
    moves = [option["node"]] if option.get("node") is not None else public["moves"]
    pos = public["pos"]
    scope = dict(kind=KIND.index(kind), action=token(f'action/{kind}/{option["action"]}'),
                 phase=token(f'outer-phase/{public["phase"]}'), boss=token(f'map-boss/{public["boss"]}'),
                 scalars=np.array([behavior / 100, f / total, public["floor"] / total, public["monster_visits"] / 8,
                     public["elite_visits"] / 5, public["belt"] / 4, float(public["region"] == "Underdocks"),
                     (pos or [-1, -1])[0] / 7, (pos or [-1, -1])[1] / total,
                     float(option.get("projection") is not None), *normalized_resources(build),
                     *normalized_resources(next_build)], np.float32))
    return build, next_build, (nodes, pos, moves), scope


def actual_option(row):
    record = row["ov"]
    if record["kind"] == "fixed":
        return {"id": row["action"], "action": row["menu"][row["action"]]}
    option, = [c for c in record["candidates"] if c["id"] == row["action"]]
    return option


class FrozenBV:
    def __init__(self, device):
        torch.set_num_threads(1)
        self.device = device
        self.model = Predictor(device).model
        self.panel = query_lock()
        self.width = 5

    @torch.inference_mode()
    def many(self, states):
        codec = Codec()
        query_by_state = []
        for public in states:
            codec.add_build(public)
            indexes = query_ids(self.panel, public)
            assert len(indexes) == self.width, (public["region"], public["boss"], indexes)
            queries = []
            for ix in indexes:
                enc = self.panel[ix][0]
                for h in (public["max"], public["hp"]):
                    queries.append(codec.add_query(public, enc, "public", h, Predictor.resolve(public, enc, h)))
            query_by_state.append(queries)
        data = codec.arrays(self.device)
        builds = data.builds(torch.arange(len(states), device=self.device))
        entities = self.model.encode_build(builds)
        resources = self.model.encode_resources(builds)
        queries = data.queries(torch.tensor(query_by_state, device=self.device))
        hp = queries[-1][..., 0] * 100
        logits = self.model.score_queries(entities, resources, queries)
        d, l, w = derived(logits.reshape(-1, 2), hp.reshape(-1))
        out = torch.stack((d, l, w), -1).reshape(len(states), self.width, 2, 3).cpu().numpy()
        encoded = torch.cat((entities[2], resources), -1).cpu().numpy()
        return [(encoded[i], np.asarray(query_ids(self.panel, s), np.uint8), out[i]) for i, s in enumerate(states)]


def safe_state(public):
    """Fail closed on missing/invalid public contexts instead of imputing a query."""
    try:
        state = public_build(public)
        valid = (state["act"] == 1 and state["ascension"] == 10 and
                 1 <= state["hp"] <= state["max"] and len(query_ids(query_lock(), state)) == 5)
        return state if valid else None
    except (KeyError, TypeError):
        return None


def target_vector(row, record, total, end_floor, boundaries):
    f = root_floor(row)
    y = np.zeros(6 + 3 * 4, np.float32)
    mask = np.zeros_like(y, dtype=bool)
    futures = [None] * 3
    if record["status"] not in ("Boss1Clear", "Death"):
        return f, y, mask, futures
    won = record["status"] == "Boss1Clear"
    z = 1. if won else (record["terminal_boss"] or {}).get("z")
    assert f <= end_floor, (f, end_floor, row)
    y[3:6] = [(end_floor - f) / total, z or 0., float(won)]
    mask[3:6] = [True, z is not None, True]
    for i, k in enumerate(HORIZONS):
        if f + k > total:
            continue
        mask[i] = True
        state = boundaries.get(f + k)
        if state is None:
            continue
        y[i] = 1.
        block = slice(6 + 4*i, 10 + 4*i)
        y[block] = normalized_resources(state)
        mask[block] = True
        futures[i] = safe_state(state)
    return f, y, mask, futures
