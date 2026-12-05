"""Read a bounded sample of already-open public C ledgers. No simulation or training."""
from collections import Counter, defaultdict
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments"
ASSETS = ROOT.parent / "sts2-assets"
sys.path.insert(0, str(ROOT / "engine/CombatValue"))
from encode import card_table, simple_draw

ZONES = ("top", "bottom", "hand", "discard", "exhaust", "play")
BOARD = set(ZONES) | {"phase", "turn", "round", "bag", "enemies", "powers", "relics", "potions",
                      "potion_slots", "choice", "hp", "max_hp", "energy", "max_energy", "block", "terminal"}
CARD = {"kind", "level", "cost", "base_cost", "cost_modifiers", "enchantments", "variables",
        "card_type", "target", "damage", "block", "replay", "affliction", "keywords", "tags"}
ENEMY = {"kind", "hp", "max_hp", "block", "powers", "intent", "attack",
         "visible_intents", "previous_intent", "consecutive"}


@lru_cache(maxsize=16)
def read(path, expected=None):
    raw = path.read_bytes()
    if expected:
        assert sha256(raw).hexdigest() == expected, path
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def asset(pin):
    return read(ASSETS / pin["path"], pin["sha256"])


def spread(seq, count):
    return [seq[i * (len(seq) - 1) // (count - 1)] for i in range(count)]


def rep12a(split):
    index = read(EXP / "m1-rep-12a/experience-index.json.gz")
    pins = sorted((p for j in index if j["split"] == split for p in j["shards"]), key=lambda p: p["path"])
    for p in spread(pins, 8):
        for w in asset(p):
            for f in w["settled"]:
                yield w["world"], f["room"], f["enc"], f["deck"], f["cs"], w["cards"]


def rep12h():
    catalog = read(EXP / "m1-rep-12i-hard/inventory.json")
    for entry in catalog["rooms"].values():
        idx = asset(entry["index"])
        for r in spread(idx["rows"], 24):
            w = asset(idx["sources"][r["source"]])[r["world_index"]]
            f = w["settled"][r["fight_index"]]
            assert w["world"] == r["world"] and f["entry_step"] == r["entry_step"]
            assert f["enc"] == r["enc"] and f["room"] == r["room"]
            yield w["world"], f["room"], f["enc"], f["deck"], f["cs"], w["cards"]


def flat(path):
    ledger = read(EXP / path)
    deck_by_entry = {}
    if path.startswith("m1-rep-12i-hard/"):
        panel = read(EXP / "m1-rep-12i-hard/natural-panel.json", ledger["panel"])
        deck_by_entry = {(e["job"]["seed"], len(e["job"]["prefix"])): e["deck"] for e in panel["panels"]["Natural"]}
    for p in spread(ledger["files"], 8):
        for f in asset(p)["records"]:
            assert f["verified"]
            deck = f["deck"] if "deck" in f else deck_by_entry[f["seed"], f["offset"]]
            yield f["seed"], f["room"], f["enc"], deck, f["C"], None


def compact(b, deck):
    table = []
    lookup = {}

    def index(c):
        key = json.dumps(c, sort_keys=True, separators=(",", ":"))
        if key not in lookup:
            lookup[key] = len(table)
            table.append(c)
        return lookup[key]

    ids = [index(c) for c in deck]
    board = {**b, **{z: [index(c) for c in b[z]] for z in ZONES}}
    board["bag"] = [(index(c), n) for c, n in b["bag"]]
    return board, ids, table


def inventory(records):
    counts = defaultdict(Counter)
    worlds = defaultdict(set)
    encounters = defaultdict(set)
    for world, room, enc, deck, cs, table in records:
        s = counts[room]
        worlds[room].add(world)
        encounters[room].add(enc)
        s["fights"] += 1
        for _, original in cs:
            assert BOARD <= original.keys() and original["terminal"] is None
            if table is None:
                b, ids, local = compact(original, deck)
            else:
                b, ids, local = original, deck, table
            card_ids = set(ids)
            in_combat = Counter()
            for z in ZONES:
                in_combat.update(b[z])
            for i, n in b["bag"]:
                assert n > 0
                in_combat[i] += n
            card_ids.update(in_combat)
            assert all(type(i) is int and 0 <= i < len(local) and CARD <= local[i].keys() for i in card_ids)
            assert all(ENEMY <= e.keys() for e in b["enemies"])
            c = [local[i] for i in in_combat]
            current = len(b["top"]) + len(b["bottom"]) + sum(n for _, n in b["bag"])
            s["C"] += 1
            s["C_phase"] += b["phase"] == "PlayerTurnStart"
            s["top"] += bool(b["top"])
            s["bottom"] += bool(b["bottom"])
            s["hand"] += bool(b["hand"])
            s["discard"] += bool(b["discard"])
            s["exhaust"] += bool(b["exhaust"])
            s["fixed_base_fee_delta"] += any(x["base_cost"] >= 0 and x["cost"] != x["base_cost"] for x in c)
            s["fee_modifier"] += any(x["cost_modifiers"] for x in c)
            s["enchant"] += any(x["enchantments"] for x in c)
            s["vars"] += any(x["variables"] for x in c)
            s["dynamic_choices"] += b["choice"] is not None
            s["multiple_identical_bag"] += any(n > 1 for _, n in b["bag"])
            s["legacy_draw"] += simple_draw(b, ids, card_table(local))
            s["pile_at_least_5"] += current >= 5
            s["pile_at_least_10"] += current >= 10
            s["pile_at_least_20"] += current >= 20
            for e in b["enemies"]:
                s["dead_slots"] += e["hp"] <= 0
                if e["hp"] <= 0:
                    continue
                s["live"] += 1
                s["intent"] += bool(e["intent"] or e["visible_intents"])
                s["attack"] += e["attack"] is not None
                s["previous"] += e["previous_intent"] is not None
                s["move_id"] += "move_id" in e
    for room, row in counts.items():
        row["worlds"] = len(worlds[room])
        row["encounters"] = len(encounters[room])
    return counts


def review_intents():
    root = EXP / "m1-rep-12j-hard-learn/review"
    workspace_pins = {ROOT / p["file"]: p["sha256"] for p in read(root / "archive.json")["workspace"]}
    result = {}
    for file in sorted(root.glob("case-*/witness.json.gz")):
        data = read(file, workspace_pins[file])
        current = {}
        for arm, saved in data["full"].items():
            proof = saved["verified"]
            assert proof["verified"]
            cs = proof["fight"]["cs"]
            signatures = Counter("+".join(e["visible_intents"] or [e["intent"] or "?"])
                                 for _, frame in cs for e in frame["enemies"] if e["hp"] > 0)
            current[arm] = {"C": len(cs), "current_visible": signatures}
        result[data["case"]["enc"]] = current
    assert len(result) == 5
    return result


def main():
    inputs = {
        "12A/U5313/train": rep12a("train"),
        "12A/U5313/dev": rep12a("dev"),
        "12H/A32/inventory": rep12h(),
        "12J/O96/train": flat("m1-rep-12j-hard-learn/first/train-O96.json"),
        "12J/A32/matched": flat("m1-rep-12j-hard-learn/first/train-A32.json"),
        "12I/O96/Natural-dev": flat("m1-rep-12i-hard/natural-O96.json"),
        "12I/A32/Natural-dev": flat("m1-rep-12i-hard/natural-A32.json"),
    }
    result = {"experience": {name: inventory(rows) for name, rows in inputs.items()},
              "review_public_intents": review_intents()}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
