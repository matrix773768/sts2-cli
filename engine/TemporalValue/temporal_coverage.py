"""Hash-checked read-only compatibility pass over the complete 12J O96 training source."""
import argparse
from collections import Counter, defaultdict
import gzip
from pathlib import Path
from time import perf_counter, process_time

import orjson

from temporal_features import FPS, POOLS, SCHEMA, WINDOWS, encode_public
from temp_paths import ASSET, BASE, LEARN, OUT, sha, save

SOURCE = LEARN / "train-O96.json"


def load_raw(path):
    raw = path.read_bytes()
    return orjson.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def training_shards(limit=None):
    manifest = load_raw(SOURCE)
    assert manifest["complete"] and manifest["teacher_budget"] == "O96"
    assert manifest["identity"]["teacher"] == "old C"
    for pin in manifest["files"][:limit]:
        path = ASSET / pin["path"]
        assert sha(path) == pin["sha256"]
        shard = load_raw(path)
        assert shard["identity"] == manifest["identity"]
        yield pin, shard["records"]


def training_examples(limit=None, fight_counts=None):
    """Yield immutable raw C plus the independently scoped MC target."""
    for pin, records in training_shards(limit):
        for record in records:
            assert record["verified"] and record["room"] in ("Elite", "Boss")
            if fight_counts is not None:
                fight_counts[record["room"]] += 1
                fight_counts[record["room"] + "/without_C"] += not record["C"]
            for step, board in record["C"]:
                if board["phase"] != "PlayerTurnStart" or board["terminal"] is not None:
                    raise ValueError((pin, record["seed"], step))
                yield record["room"], record["enc"], record["seed"], record["offset"], step, board, record["deck"], board["hp"] - record["hp"]


def count_one(rows, feats):
    for t in range(WINDOWS):
        c = rows[t]
        d = feats.draw
        c["C"] += 1
        c["draw/" + d.mode[t]] += 1
        c["initial_nonempty"] += d.opening > 0
        c["has_any_draw_feature"] += any(pool[t][0] and pool[t][0][0] is not None for pool in d.pools.values())
        c.update("draw_reason/" + reason for reason in d.reasons[t])
        for z in POOLS:
            vals, mode = d.pools[z][t]
            if vals:
                c["nonempty_pool/" + z] += 1
                c["pool/" + z + "/" + mode] += 1
        for e in feats.enemies:
            if not e.alive:
                c["dead_slot"] += 1
                continue
            w = e.windows[t]
            c["live_enemy"] += 1
            c["phase/" + w.mode] += 1
            c["phase_resolved"] += w.move is not None
            c["intent_available"] += bool(w.tags)
            c["effects_known"] += w.move is not None and w.move.effects_known
            c["raw_damage_known"] += w.move is not None and w.move.raw is not None
            c["hits_known"] += w.move is not None and w.move.hits is not None
            c["current_preview"] += w.preview is not None
            c["current_mechanism"] += bool(e.events)
            c["conditional_reference"] += w.conditional
            c["mechanism_available"] += bool(e.events) or (w.move is not None and w.move.effects_known)
            for field, reason in w.missing:
                c[f"missing/{field}/{reason}"] += 1
            if w.reason:
                c["phase_reason/" + w.reason] += 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit-shards", type=int)
    opt = parser.parse_args()
    out = OUT / ("coverage.json" if opt.limit_shards is None else "coverage-preview.json")
    counts = defaultdict(lambda: [Counter() for _ in range(WINDOWS)])
    worlds = defaultdict(set)
    battles = defaultdict(set)
    wall, cpu = perf_counter(), process_time()
    encode = 0.
    fight_counts = Counter()
    for room, enc, seed, offset, step, board, _, label in training_examples(opt.limit_shards, fight_counts):
        start = perf_counter()
        feats = encode_public(board)
        encode += perf_counter() - start
        for key in ("all", room, f"{room}/{enc}"):
            worlds[key].add(seed)
            battles[key].add((seed, offset))
            count_one(counts[key], feats)
    if opt.limit_shards is None:
        assert counts["Elite"][0]["C"] == 32923 and counts["Boss"][0]["C"] == 57888
        assert fight_counts["Elite"] == fight_counts["Boss"] == 8192
        assert len(battles["all"]) == 16384 - fight_counts["Elite/without_C"] - fight_counts["Boss/without_C"]
    manifest = load_raw(SOURCE)
    save(out, dict(schema=SCHEMA, rules=FPS, base=BASE, source=str(SOURCE.relative_to(SOURCE.parents[3]).as_posix()),
                   source_sha256=sha(SOURCE), teacher=manifest["identity"], shard_count=len(manifest["files"][:opt.limit_shards]),
                   source_fights=fight_counts,
                   elapsed_wall_s=perf_counter()-wall, cpu_s=process_time()-cpu, feature_seconds=encode,
                   strata={k: dict(worlds=len(worlds[k]), fights=len(battles[k]), windows=counts[k])
                           for k in sorted(counts)}))
    print("Coverage", counts["all"][0]["C"], "C", len(battles["all"]), "fights", perf_counter()-wall, flush=True)


if __name__ == "__main__":
    main()
