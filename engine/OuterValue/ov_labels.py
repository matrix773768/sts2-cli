"""Build split-local features and masked labels from verified native trajectories."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from time import perf_counter, sleep, time
import os

import numpy as np

from ov_paths import OUT, RAW, deadline, open_pin, pin, read, save, sha
from ov_features import (FrozenBV, anchors, actual_option, candidate_input, compressed_graph, query_lock,
                         safe_state, slug, target_vector)
from semantics import make_records

CHUNK = 32
BV_BATCH = 128


@lru_cache(maxsize=4096)
def mechanism(name, serial):
    import json
    records, _, _ = make_records(0, name, json.loads(serial))
    return {tag for item in records for tag in item if isinstance(tag, str) and tag in
            {"exhaust_self", "exhaust_other", "card_exhausted", "lose_hp", "unblocked_hp_loss_own_turn"}}


def coverage_bank(rows):
    groups = defaultdict(lambda: dict(counts=Counter(), builds=set(), by_stage=defaultdict(set),
                                     cards=Counter(), relics=Counter(), offers=Counter(), picks=Counter()))
    for record in rows:
        w = record["world"]
        entry = groups[record["spec"]["epsilon"]]
        c = entry["counts"]
        c["worlds"] += 1
        c["end/" + record["status"]] += 1
        c["boss_attempts"] += record["status"] == "Death"
        c["boss_verified"] += "z" in (record["terminal_boss"] or {})
        c["natural_started"] += len(w["ov_fights"])
        c["natural_resolved"] += len(w["settled"])
        c["natural_potions"] += sum(f["potions"] for f in w["settled"])
        for fight in w["ov_fights"]:
            c["room/" + fight["room"]] += 1
            c["low_hp"] += fight["entry"]["hp"] <= 20
        _, _, boundaries = anchors(w)
        for floor, s in boundaries.items():
            cards = [x["kind"] for x in s["deck"]]
            relics = [x[0] for x in s["relics"]]
            fingerprints = sorted(slug(card) for card in s["deck"])
            fp = sha256(slug((fingerprints, sorted(relics), s["max"])).encode()).digest()
            entry["builds"].add(fp)
            entry["by_stage"][min(floor // 4, 3)].add(fp)
            c["build_observations"] += 1
            entry["cards"].update(set(cards))
            entry["relics"].update(set(relics))
            flags = set().union(*(mechanism(card["kind"], slug(card)) for card in s["deck"]))
            c["exhaust_engine"] += "card_exhausted" in flags and bool(flags & {"exhaust_self", "exhaust_other"})
            c["self_damage_engine"] += {"lose_hp", "unblocked_hp_loss_own_turn"} <= flags
            c["both_engines"] += ({"lose_hp", "unblocked_hp_loss_own_turn", "card_exhausted"} <= flags and
                                  bool(flags & {"exhaust_self", "exhaust_other"}))
        for row in w["rows"]:
            decision = row["ov"]
            kind = decision["kind"]
            c[f"menu/{kind}"] += 1
            if "reason" in decision:
                c[f"reason/{decision['reason']}"] += 1
            c[f"changed/{kind}"] += row["action"] != decision["base"]
            if kind != "card":
                continue
            before = Counter(x["kind"] for x in row["ov_pre"]["deck"])
            offered = set()
            for a in decision["candidates"]:
                added = set(Counter(x["kind"] for x in a["projection"]["deck"]) - before)
                offered.update(added)
                if a["id"] == row["action"]:
                    entry["picks"].update(added)
            entry["offers"].update(offered)
    return dict(groups)


def compact_coverage(groups):
    out = {}
    for e, values in groups.items():
        menus = values["counts"]["menu/card"]
        rates = {name: dict(exposure=n/menus, selection_on_exposure=values["picks"][name]/n)
                 for name, n in values["offers"].items()}
        out[e] = {**values, "builds": len(values["builds"]), "rates": rates,
                  "by_stage": {s: len(fps) for s, fps in values["by_stage"].items()}}
    return out


def asset_cover(rows):
    return compact_coverage(coverage_bank(rows))


class FeatureRows:
    def __init__(self, bv):
        self.bv = bv
        self.states = []
        self.unique = {}
        self.graphs = []
        self.graph_lookup = {}
        self.rows = []

    def state(self, public):
        key = slug(public)
        if key not in self.unique:
            self.unique[key] = len(self.states)
            self.states.append(public)
        return self.unique[key]

    def graph(self, nodes, pos, moves):
        key = slug((nodes, pos, moves))
        if key not in self.graph_lookup:
            self.graph_lookup[key] = len(self.graphs)
            self.graphs.append(compressed_graph(nodes, pos, moves))
        return self.graph_lookup[key]

    def add(self, inputs, target, meta):
        original, projected, route, scope = inputs
        if safe_state(original) is None or safe_state(projected) is None:
            return False
        y, mask, futures = target
        self.rows.append(dict(original=self.state(original), projected=self.state(projected),
                              graph=self.graph(*route), **scope, y=y, mask=mask, meta=meta,
                              future=[self.state(f) if f is not None else -1 for f in futures]))
        return True

    def fixed_arrays(self):
        if not self.rows:
            return None, []
        result = {name: np.stack([r[name] for r in self.rows]) for name in self.rows[0] if name != "meta"}
        result["graphs"] = np.stack(self.graphs)
        result["world_id"] = np.asarray([r["meta"]["seed"] for r in self.rows], np.int64)
        return result, [r["meta"] for r in self.rows]

    def tensor(self):
        blocks = []
        for i in range(0, len(self.states), BV_BATCH):
            blocks.extend(self.bv.many(self.states[i:i+BV_BATCH]))
        arrays, meta = self.fixed_arrays()
        if arrays is None:
            return None, []
        state, query, prediction = (np.stack(part) for part in zip(*blocks, strict=True))
        graphs, world_id = arrays.pop("graphs"), arrays.pop("world_id")
        arrays.update(state=state, query=query, bv=prediction, graphs=graphs, world_id=world_id)
        return arrays, meta


def feature_rows(rows, split, bv=None):
    bank = FeatureRows(bv)
    receipt = Counter()
    for record in rows:
        world = record["world"]
        spec = record["spec"]
        total, end_floor, boundaries = anchors(world)
        if world["status"] not in ("Boss1Clear", "Death"):
            receipt["technical_worlds"] += 1
            continue
        receipt["resolved_worlds"] += 1
        for row in world["rows"]:
            s = row["ov_pre"]
            f, y, mask, futures = target_vector(row, record, total, end_floor, boundaries)
            decision = row["ov"]
            nodes = world["maps"][row["pre"]["map"]]
            current = actual_option(row)
            ipt = candidate_input(s, nodes, current, spec["epsilon"], decision["kind"], f, total)
            meta = dict(seed=spec["seed"], step=row["step"], stage=f, total=total, status=world["status"],
                        epsilon=spec["epsilon"], hp=s["hp"], room=None, floor=end_floor,
                        outcome=int(world["status"] == "Boss1Clear"), boss=world["boss"],
                        boss_reached=world["reached"], last=world["ov_end"]["floor"], actual=row["action"],
                        base=decision["base"], p=decision["p"], kind=decision["kind"], eligible=False,
                        phase=s["phase"], cards=[c["kind"] for c in s["deck"]], relics=[r[0] for r in s["relics"]])
            if current.get("node") is not None:
                meta["room"] = nodes[current["node"]][1]
            if not bank.add(ipt, (y, mask, futures), meta):
                receipt["unsupported_state"] += 1
                continue
            receipt["actual_rows"] += 1
            # Archive scores for every supported legal candidate. Only actual
            # rows carry observations. IPS root selection is performed later
            # from public menu type and chronological order alone.
            options = decision.get("candidates", ())
            if split == "confirm" and len(options) >= 2:
                meta.update(eligible=True, ids=[a["id"] for a in options], action=current["action"])
                for option in options:
                    if option["id"] == row["action"]:
                        continue
                    ipt = candidate_input(s, nodes, option, spec["epsilon"], decision["kind"], f, total)
                    assert bank.add(ipt, (np.zeros_like(y), np.zeros_like(mask), [None]*3),
                                    dict(seed=spec["seed"], step=row["step"], alt=option["id"], action=option["action"]))
                    receipt["unvisited_candidates"] += 1
    return bank, dict(receipt)


def label(rows, bv, split):
    bank, receipt = feature_rows(rows, split, bv)
    return *bank.tensor(), receipt


def store_arrays(path, arrays):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".writing")
    with temporary.open("wb") as f:
        np.savez(f, **arrays)
    os.replace(temporary, path)


def make_shard(paths, bv, role, index):
    records = [read(path) for path in paths]
    data, meta, receipt = label(records, bv, role)
    if data is None:
        return None, receipt
    raw = RAW / "labels" / role / f"{index:05d}.npz"
    catalog = raw.with_suffix(".json.gz")
    store_arrays(raw, data)
    save(catalog, meta)
    return dict(tensors=pin(raw), records=pin(catalog), worlds=[r["spec"]["seed"] for r in records],
                rows=len(meta), builds=len(data["state"]), graphs=len(data["graphs"])), receipt


def main(role, device, watch=False):
    if role == "confirm":
        seal = read(OUT / "model-sealed.json")
        open_pin(seal["best"])
    basis = OUT / ("pilot.json" if role == "pilot" else f"production-{role}.json")
    if watch:
        sources = read(OUT / f"plan-{role}.json")
    else:
        sources = [r["spec"] for r in read(basis)["pins"]]
    bv = FrozenBV(device)
    started = perf_counter()
    stats = Counter()
    indexes = []
    cutoff = deadline("confirm" if role == "confirm" else "labels")
    journal = RAW / "label-journal" / role
    for i in range(0, len(sources), CHUNK):
        if time() >= cutoff:
            break
        specs = sources[i:i+CHUNK]
        catalog = journal / f"{i:05d}.json"
        paths = [RAW / "source" / s["role"] / f'{s["seed"]}.json.gz' for s in specs]
        while watch and not (all(p.exists() for p in paths) or basis.exists()) and time() < cutoff:
            sleep(4)
        if catalog.exists() and watch:
            cached = read(catalog)
            shard, receipt = cached["shard"], cached["stats"]
        else:
            shard, receipt = make_shard([p for p in paths if p.exists()], bv, role, i)
            if watch:
                save(catalog, dict(shard=shard, stats=receipt))
        stats.update(receipt)
        if shard:
            indexes.append(shard)
        print(role, i + len(specs), len(sources), receipt, round(perf_counter() - started, 2), flush=True)
    while watch and not basis.exists() and time() < cutoff:
        sleep(4)
    assert basis.exists(), "source manifest did not reach its completion boundary"
    manifest = read(basis)
    authorized = {r["spec"]["seed"] for r in manifest["pins"]}
    assert all(set(r["worlds"]) <= authorized for r in indexes)
    result = dict(index=indexes, source=sha(basis), stats=stats, world_count=sum(len(a["worlds"]) for a in indexes),
                  wall_s=perf_counter()-started, query_panel=query_lock(), device=device)
    save(OUT / f"labels-{role}.json", result)


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("role", choices=("pilot", "train", "dev", "confirm"))
    cli.add_argument("--device", default="cuda")
    cli.add_argument("--watch", action="store_true")
    args = cli.parse_args()
    main(args.role, args.device, args.watch)
