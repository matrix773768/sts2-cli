"""Bridge verified OUTER-1 labels and OUTER-2 natural rooms to the BV64 contract."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import gzip
from time import perf_counter

import orjson

from bs_paths import ASSET, BV, OV, OUT, RAW, open_pin, pin, read, save, sha
from bs_boss import recover_legacy_boss
from enemy_features import registry

PERSISTENT = ("deck", "instances", "relics", "native_counters", "potions", "potion_slots", "belt", "hp",
              "max", "gold", "region", "act", "ascension", "boss")
ROOMS = {"Weak": "ordinary", "Normal": "ordinary", "Elite": "elite", "Boss": "boss"}
FIELDS = ("deck", "relics", "potions", "potion_slots", "max", "gold", "belt", "region", "act", "ascension", "hp",
          "monster_visits", "elite_visits", "boss", "floor")


def pick_fields(s):
    return {k: s[k] for k in FIELDS}


def stage(floor):
    return "early" if floor <= 5 else "middle" if floor <= 10 else "late"


def fingerprint(s):
    return sha256(orjson.dumps((sorted(orjson.dumps(c, option=orjson.OPT_SORT_KEYS).decode() for c in s["deck"]),
                               sorted(s["relics"]), sorted(zip(s["potion_slots"], s["potions"])),
                               s["max"],s["belt"]), option=orjson.OPT_SORT_KEYS)).hexdigest()


def key(*parts):
    return int.from_bytes(sha256(orjson.dumps(["rep20-outer-3", *parts])).digest()[:8], "little")


def label(seed, s, encounter, hp, final_hp, population, tag, z=None):
    assert 0 < hp <= s["max"] and final_hp >= 0, (seed, hp, final_hp, s["max"])
    tier = registry()[encounter]["tier"]
    return dict(seed=seed, public=pick_fields(s), enc=encounter, room=ROOMS[tier], h=hp, y=final_hp,
                death=int(final_hp==0), progress=z, population=population, tag=tag)


def classify(fight, actual, previous):
    enc = actual["enc"]
    if enc not in registry() or fight["room"] not in ("Weak", "Normal", "Elite", "Boss", "Ordinary"):
        return "unregistered_or_event_battle"
    if previous is None or not previous["menu"][previous["action"]].startswith("Move {"):
        return "missing_direct_map_transition"
    entry = actual["entry"]
    before = previous["ov_pre"]
    if previous["ov_post"] != entry or fight["entry"] != entry["hp"]:
        return "entry_hp_or_native_snapshot_mismatch"
    if any(before[k] != entry[k] for k in PERSISTENT):
        return "changed_permanent_or_resource_on_entry"
    tier = registry()[enc]["tier"]
    if registry()[enc]["region"].lower() != entry["region"].lower():
        return "cross_region"
    if tier in ("Weak", "Normal") and (tier == "Weak") != (before["monster_visits"] < 3):
        return "ordinary_tier_boundary"
    if tier == "Boss" and entry["boss"] != enc:
        return "wrong_visible_boss"
    if not 0 < fight["entry"] <= entry["max"] or fight["win"] != (fight["hp"] > 0):
        return "incoherent_settlement"
    return None


def snapshots(record):
    world = record["world"]
    positioned = {}
    for row in world["rows"]:
        s = row["ov_pre"]
        action = row["menu"][row["action"]]
        if s["phase"] == "MapChoice" and s["boss"] and s["hp"] > 0 and action.startswith("Move {"):
            positioned[s["floor"]] = dict(step=row["step"], public=pick_fields(s))
    return list(positioned.values())


def bridge(item):
    spec, ref = item["spec"], item["file"]
    raw = (ASSET / ref["path"]).read_bytes()
    assert len(raw) == ref["bytes"] and sha256(raw).hexdigest() == ref["sha256"]
    x = orjson.loads(gzip.decompress(raw))
    assert x["spec"] == spec and x["verified"] and x["result"]["verified"] and not x["result"]["invalid"]
    seed = spec["seed"]
    world = x["world"]
    assert x["result"]["arm"] == "B2-NBC"
    out = []
    counts = Counter()
    rejected = []
    rows = {r["step"]+1:r for r in world["rows"]}
    got = {f["entry_step"]:f for f in world["settled"]}
    for act in world["ov_fights"]:
        step = act["step"]
        fight = got.get(step)
        if fight is None:
            counts["unsettled_natural"] += 1
            continue
        bad = classify(fight, act, rows.get(step))
        if bad:
            counts["rejected/"+bad] += 1
            rejected.append((step,bad,act["enc"]))
            continue
        public = act["entry"] | {k:rows[step]["ov_pre"][k] for k in ("monster_visits", "elite_visits")}
        natural_z = 1. if act["room"]=="Boss" and fight["win"] else None
        packet = label(seed, public, act["enc"], fight["entry"], fight["hp"], "OV2-natural", step, natural_z)
        out.append(packet)
        counts["natural"] += 1
    assay = x["terminal_boss"]
    if x["status"] == "Death":
        try:
            z = recover_legacy_boss(assay)
            if z is not None:
                actual_end = x["native_transcript"]["end"]
                source_end = assay["entry"]["source"]
                assert all(source_end[k] == actual_end[k] for k in PERSISTENT if k != "hp"), "terminal inventory changed"
        except (AssertionError, KeyError, ValueError) as err:
            z = None
            rejected.append(("terminal", str(err)[:160], world["boss"]))
        if z is None:
            counts["assay_missing"] += 1
        else:
            root = assay["entry"]
            assert root["source"]["max"] == root["entry_hp"] and root["source"]["boss"] == root["encounter"]
            packet = label(seed, root["source"], root["encounter"], root["entry_hp"], assay["hp"],
                           "OV2-assay", "terminal", z)
            out.append(packet)
            counts["assay"] += 1
            counts["recovered_assay_Z"] += "z" not in assay
    return dict(seed=seed, epsilon=spec["epsilon"], ref=ref, tape=world["tape"], snapshots=snapshots(x),
                labels=out, counts=counts, rejected=rejected)


def legacy():
    plan = BV / "plan-train.json.gz"
    ledger = BV / "labels-train-main.json.gz"
    assert sha(plan) == read(BV / "model-sealed.json")["panels"]["train"]
    basis = read(ledger)["receipts"]
    records = {r["identity"]:r for r in basis if r.get("identity") is not None}
    labels = []
    for group in read(plan)["rows"]:
        packet = records[group["identity"]]
        assert packet["seed"] == group["seed"]
        for result in packet["results"]:
            if not result["verified"]:
                continue
            view = group["views"][result["view"]]
            query, = (q for q in view["queries"] if (q["enc"],q["mode"])==(result["enc"],result["mode"]))
            assert query["keys"][result["i"]] == result["key"]
            state = view["public"]
            hp, final = result["h"], result["y"]
            assert result["z"] == int(final == 0)
            progress = 1. if result["room"] == "boss" and final > 0 else None
            labels.append(label(group["seed"], state, result["enc"], hp, final, "BV1-train",
                               [group["identity"], result["view"], result["i"]], progress))
    raw = RAW / "reuse" / "bv1.json.gz"
    save(raw, labels)
    save(OUT / "reuse-bv1.json", dict(plan=sha(plan), ledger=sha(ledger), labels=pin(raw), n=len(labels),
                                    worlds=len({r["seed"] for r in labels})))
    print("reused BV1 training labels", len(labels), flush=True)


def batch(worlds):
    i, rows = worlds
    data = [bridge(r) for r in rows]
    path = RAW / "reuse" / "ov2" / f"{i:04d}.json.gz"
    save(path, data)
    counts = Counter()
    for r in data:
        counts.update(r["counts"])
    return dict(file=pin(path), worlds=[r["seed"] for r in data], counts=counts,
                snapshots=sum(len(r["snapshots"]) for r in data))


def audit():
    begin = perf_counter()
    legacy()
    manifest = OV / "production-train.json"
    pins = read(manifest)["pins"]
    assert all(r["spec"]["role"] == "train" for r in pins)
    group = 24
    receipts = []
    counts = Counter()
    work = [(i, pins[i:i+group]) for i in range(0, len(pins), group)]
    with ProcessPoolExecutor(max_workers=8) as pool:
        for i, shard in enumerate(pool.map(batch, work)):
            receipts.append(shard)
            counts.update(shard["counts"])
            if i % 16 == 15:
                print("audited upstream sources", (i+1)*group, dict(counts), flush=True)
    save(OUT / "reuse-ov2.json", dict(basis=sha(manifest), shards=receipts, counts=counts, n=len(pins),
                                     snapshots=sum(r["snapshots"] for r in receipts), wall_s=perf_counter()-begin))
    print("compatibility audit complete", len(pins), dict(counts), perf_counter()-begin, flush=True)


if __name__ == "__main__":
    audit()
