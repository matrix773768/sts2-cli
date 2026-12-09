"""One pass over FULL-certified natural evidence. Preserve raw public facts and B40 inputs."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
from functools import lru_cache
from hashlib import sha256
import sys
from time import perf_counter

import numpy as np
import orjson

from act2_adapt_job import BASE, DOMAINS, HISTORY, POLICY, PRIOR, REPO, TIERS, open_pin, output, pin, read, save, sha
sys.path.insert(0, str(REPO / "engine/CombatValue"))
from encode import Inventory, card_table

ZONES = ("hand", "play", "discard", "exhaust", "top", "bottom")
ARMS = ("Legacy-A2", "OV1-A2", "Growth-A2")
SCHEMA = "rep22-act2-1-public-c-v1"
PARTITION_SALT = "rep22-act2-1/ancestor/v1:"


def partition(seed):
    bucket = int.from_bytes(sha256(f"{PARTITION_SALT}{seed}".encode()).digest()[:8], "big") % 100
    return "train" if bucket < 80 else "dev"


class ShardRows(Inventory):
    def __init__(self):
        super().__init__()
        self.cached_entity = lru_cache(32768)(super().entity)
        self.cards = []
        self.card_ids = {}

    def entity(self, group, zone, kind, details, values):
        return self.cached_entity(group, zone, kind, details, tuple(values))

    def card(self, card):
        raw = orjson.dumps(card, option=orjson.OPT_SORT_KEYS)
        i = self.card_ids.get(raw)
        if i is None:
            i = self.card_ids[raw] = len(self.cards)
            self.cards.extend(card_table([card]))
        return i


def compact(board, encoder):
    state = dict(board)
    for zone in ZONES:
        state[zone] = [encoder.card(card) for card in board[zone]]
    state["bag"] = [(encoder.card(card), n) for card, n in board["bag"]]
    return state


def increment(counter, field, values):
    counter.update(f"{field}/{value}" for value in values)


def extract(part):
    begin = perf_counter()
    source = open_pin(part["raw"])
    worlds = orjson.loads(gzip.decompress(source.read_bytes()))
    assert [w["seed"] for w in worlds] == part["seeds"]
    load_s = perf_counter() - begin
    encoder = ShardRows()
    fights, features, meta = [], [], []
    coverage, masks, timings = Counter(), Counter(), Counter()
    for bundle in worlds:
        seed = bundle["seed"]
        split = partition(seed)
        assert set(bundle["arms"]) == set(ARMS)
        for arm in ARMS:
            row = bundle["arms"][arm]
            assert row["seed"] == seed and row["result"]["arm"] == "B2-NBC"
            if not row["verified"]:
                masks[f'uncertified/{row["status"]}'] += 1
                continue
            proof = row["proof"]
            assert proof["actual"] and proof["outside"]
            result = row["result"]
            for kind in ("b_receipts", "c_receipts"):
                timings[kind] += len(result.get(kind, ()))
            world = row["world"]
            act2 = {f["step"]: f for f in world["ov_fights"] if f["entry"]["act"] == 2}
            for fight in world["settled"]:
                step = fight["entry_step"]
                if step not in act2:
                    continue
                entry = act2.pop(step)
                room, encounter = fight["room"], fight["enc"]
                assert (room, encounter, fight["floor"]) == (entry["room"], entry["enc"], entry["floor"])
                win = fight["win"]
                valid = isinstance(win, bool) and (fight["hp"] > 0 if win else fight["hp"] <= 0)
                y = max(fight["hp"], 0) if valid else None
                deck = [encoder.card(world["cards"][cid]) for cid in fight["deck"]]
                points = []
                tier = TIERS.index(room) if room in TIERS else -1
                seen = set()
                for global_step, b in fight["cs"]:
                    state = compact(b, encoder)
                    eligible = valid and b["phase"] == "PlayerTurnStart" and b["terminal"] is None and b["hp"] > 0
                    points.append([global_step, eligible, state])
                    if not eligible:
                        masks["ineligible_public_boundary"] += 1
                        continue
                    indices = encoder.board(state, deck, encoder.cards)
                    seen.add(tuple(indices))
                    features.append(indices)
                    meta.append((seed, int(split == "dev"), len(fights), tier, b["hp"], y,
                                 1 + len(b["enemies"]), global_step))
                    increment(coverage, "enemy", (e["kind"] for e in b["enemies"]))
                    increment(coverage, "enemy_power", (k for e in b["enemies"] for k, _ in e["powers"]))
                    increment(coverage, "player_power", (k for k, _ in b["powers"]))
                    increment(coverage, "nonempty_card_fields", (k for k in ("top", "bottom", "choice") if b[k]))
                    increment(coverage, "hp_bucket", (f'{room}/{b["hp"] // 10 * 10}',))
                    increment(coverage, "floor", (f'{room}/{fight["floor"]}',))
                    increment(coverage, "end", (f'{split}/{room}/{"win" if win else "death"}',))
                coverage[f"duplicate_C/{room}"] += sum(p[1] for p in points) - len(seen)
                coverage[f"fights/{split}/{room}/{encounter}/{win}/{valid}"] += 1
                fights.append(dict(seed=seed, split=split, arm=arm, room=room, encounter=encounter,
                                   floor=fight["floor"], entry_step=step, entry=entry["entry"],
                                   before=fight["before"], after=fight["after"], win=win, y=y,
                                   valid=valid, end_hp=fight["hp"], terminal_status=row["status"],
                                   proof_index=[seed, arm], deck=deck, points=points))
            masks["unsettled_entries"] += len(act2)
            for step, entry in act2.items():
                fights.append(dict(seed=seed, split=split, arm=arm, room=entry["room"], encounter=entry["enc"],
                                   floor=entry["floor"], entry_step=step, entry=entry["entry"], valid=False,
                                   y=None, terminal_status=row["status"], proof_index=[seed, arm], points=[]))
    cards = list(encoder.card_ids)
    for raw in cards:
        card = orjson.loads(raw)
        coverage[f'card/{card["kind"]}'] += 1
        coverage.update(f"card_attribute/{k}" for k in ("enchantments", "cost_modifiers", "variables", "replay") if card[k])
        if card["affliction"] != "None":
            coverage["card_attribute/affliction"] += 1
    folder = output() / "shards"
    public = folder / f'{part["part"]:05}.json.gz'
    tokens = public.with_suffix("").with_suffix(".npz")
    payload = dict(schema=SCHEMA, source=part["raw"], cards=[orjson.loads(raw) for raw in cards], fights=fights)
    public.write_bytes(gzip.compress(orjson.dumps(payload), compresslevel=2, mtime=0))
    lengths = np.fromiter(map(len, features), dtype=np.int32, count=len(features))
    ptr = np.r_[0, lengths.cumsum(dtype=np.int32)]
    values = np.fromiter((t for state in features for t in state), dtype=np.int32, count=ptr[-1])
    meta = np.array(meta, dtype=np.int64).reshape(-1, 8)
    np.savez_compressed(tokens, table=np.asarray(encoder.table, dtype=np.float32), ptr=ptr, values=values,
                        meta=meta, loss=(meta[:, 4] - meta[:, 5]).astype(np.float32))
    return dict(part=part["part"], source=part["raw"], public=pin(public), tensors=pin(tokens),
                fights=len(fights), C=len(meta), masks=dict(masks), coverage=dict(coverage),
                historical_receipts=dict(timings), seeds=part["seeds"], seconds=perf_counter()-begin, load_s=load_s)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--limit", type=int)
    cli = parser.parse_args()
    begin = perf_counter()
    source = HISTORY / "confirm-v1/result.json"
    original = read(source)
    archived = read(PRIOR / "external-index.json")
    digests = {entry["path"]: entry for entry in archived}
    assert digests[pin(source)["path"]] == pin(source)
    assert read(POLICY)["id"] == "B2-NBC"
    parts = original["parts"][:cli.limit]
    seeds = [s for p in parts for s in p["seeds"]]
    assert len(seeds) == len(set(seeds))
    assert all(p["raw"] == digests[p["raw"]["path"]] for p in parts)
    new = [s for lo, n in DOMAINS.values() for s in range(lo, lo+n)]
    assert len(new) == len(set(new)) and not set(seeds).intersection(new)
    (output() / "shards").mkdir()
    lock = dict(base=BASE, schema=SCHEMA, policy=sha(POLICY), initial=read(POLICY)["b40"],
                prior_archive=sha(PRIOR / "archive.json"),
                evidence=pin(source), encoder=sha(REPO / "engine/CombatValue/encode.py"),
                split={p: [s for s in seeds if partition(s) == p] for p in ("train", "dev")},
                salt=PARTITION_SALT, domains=DOMAINS, production=cli.limit is None,
                tensor_meta=["ancestor", "is_dev", "shard_fight", "hard_tier", "h", "Y", "groups", "step"])
    save(output() / "plan.json", lock)
    rows = []
    with ProcessPoolExecutor(max_workers=cli.workers) as pool:
        for row in pool.map(extract, parts):
            rows.append(row)
            if len(rows) % 8 == 0 or len(rows) == len(parts):
                save(output() / "progress.json", dict(parts=len(rows), C=sum(r["C"] for r in rows),
                                                       elapsed_s=perf_counter()-begin))
                print(f'{len(rows)}/{len(parts)} shards, {sum(r["C"] for r in rows)} public C rows', flush=True)
    totals = {field: dict(sum((Counter(row[field]) for row in rows), Counter()))
              for field in ("coverage", "masks", "historical_receipts")}
    save(output() / "result.json", dict(plan=pin(output() / "plan.json"), parts=rows, **totals,
                                        fights=sum(r["fights"] for r in rows), C=sum(r["C"] for r in rows),
                                        source_bytes=sum(r["source"]["bytes"] for r in rows),
                                        L1_bytes=sum(r["public"]["bytes"]+r["tensors"]["bytes"] for r in rows),
                                        wall_s=perf_counter()-begin))


if __name__ == "__main__":
    main()
