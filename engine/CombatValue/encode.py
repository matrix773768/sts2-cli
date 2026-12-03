"""Public observations only. Each card occurrence has a separate entity in its actual zone."""

import functools, gzip, json, zlib, math
from pathlib import Path
import numpy as np

try:
    import orjson

    loads = orjson.loads
except ImportError:
    loads = json.loads
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ASSETS = REPO.parent / "sts2-assets"
DATA = ASSETS / "trajectories/rep12a-v1"
OUT = REPO / "experiments/m1-rep-12a"
MODELS = ASSETS / "checkpoints/rep12a-v1"


@functools.lru_cache(65536)
def token(s):
    return 1 + zlib.crc32(s.encode()) % 8191


DRAW_NEUTRAL_RELICS = {
    "BurningBlood",
    "GoldenPearl",
    "WingedBoots",
    "StoneHumidifier",
    "FishingRod",
    "ArcaneScroll",
    "Kaleidoscope",
    "BoomingConch",
    "LeadPaperweight",
    "NeowsTorment",
    "Anchor",
    "Vajra",
    "OddlySmoothStone",
    "BloodVial",
    "OldCoin",
    "Strawberry",
    "Pear",
    "Mango",
    "BagOfPreparation",
    "PotionBelt",
}
DRAW_NEUTRAL_POWERS = {"Strength", "Dexterity", "Weak", "Frail", "Vulnerable", "Thorns", "Plating"}
SIMPLE_CARDS = {
    "Bash",
    "AscendersBane",
    "StrikeIronclad",
    "DefendIronclad",
    "Taunt",
    "Peck",
    "UltimateStrike",
    "Dazed",
    "Infection",
    "Slimed",
    "Injury",
    "Wound",
    "Burn",
    "Clumsy",
    "Anger",
    "Cleave",
    "Inflame",
    "TwinStrike",
    "IronWave",
    "BodySlam",
    "Uppercut",
    "Thunderclap",
    "HeavyBlade",
    "DefendSilent",
    "StrikeSilent",
    "PommelStrike",
    "ShrugItOff",
    "Bludgeon",
    "Pummel",
    "Headbutt",
}


def simple_draw(b, deck, cards):
    if (
        b["hand"]
        or any(k not in DRAW_NEUTRAL_POWERS for k, _ in b["powers"])
        or any(k not in DRAW_NEUTRAL_RELICS for k, _ in b["relics"])
    ):
        return False
    ids = set(deck) | {c for c, _ in b["bag"]}
    for z in ("play", "discard", "exhaust", "top", "bottom"):
        ids.update(b[z])
    return (
        all(cards[i][0] in SIMPLE_CARDS for i in ids)
        and sum(n for _, n in b["bag"]) + len(b["top"]) >= 5
    )


class Inventory:
    def __init__(self):
        self.table = [(0,) * 16]
        self.lookup = {self.table[0]: 0}

    def entity(self, group, zone, kind, details, values):
        nums = tuple(
            float(x) if abs(x) <= 4 else math.copysign(4 + math.log(abs(x) / 4), x) for x in values
        )
        row = (group, token(zone), token(kind), token(details), *nums, *([0.0] * (12 - len(nums))))
        idx = self.lookup.get(row)
        if idx is None:
            idx = len(self.table)
            self.table.append(row)
            self.lookup[row] = idx
        return idx

    def board(self, b, deck, cards):
        entity = self.entity
        rows = [
            entity(
                0,
                "player",
                "ironclad",
                "C",
                [
                    b["hp"] / 80,
                    b["max_hp"] / 80,
                    b["energy"] / 4,
                    b["max_energy"] / 4,
                    b["block"] / 30,
                    b["round"] / 12,
                    b["stars"] / 4,
                    b["gold"] / 150,
                ],
            )
        ]
        known = simple_draw(b, deck, cards)
        for zone in ["deck", "hand", "play", "discard", "exhaust", "top", "bottom", "bag"]:
            instances = deck if zone == "deck" else b[zone]
            if zone == "bag":
                instances = [cid for cid, n in instances for _ in range(n)]
            bag_size = sum(n for _, n in b["bag"])

            for pos, cid in enumerate(instances):
                kind, desc, mechanics = cards[cid]
                probability = -1
                if known and zone != "deck":
                    probability = (
                        min(1, max(0, 5 - len(b["top"])) / max(1, bag_size))
                        if zone == "bag"
                        else float(pos < 5) if zone == "top" else 0
                    )
                rows.append(
                    entity(
                        0,
                        zone,
                        kind,
                        desc,
                        (
                            *mechanics,
                            probability,
                            (
                                (pos + 1) / 16
                                if zone in ("top", "bottom", "hand", "play", "discard")
                                else 0
                            ),
                        ),
                    )
                )
        for zone in ("powers", "relics"):
            rows.extend(entity(0, zone, k, "", [float(v or 0) / 10]) for k, v in b[zone])
        rows.extend(
            entity(0, "potion", p, "", [s / 4]) for s, p in zip(b["potion_slots"], b["potions"])
        )
        for i, e in enumerate(b["enemies"], 1):
            desc = repr((e["intent"], e["visible_intents"], e["previous_intent"]))
            attack, hits = e["attack"] or (0, 0)
            rows.append(
                entity(
                    i,
                    "enemy",
                    e["kind"],
                    desc,
                    [
                        e["hp"] / 80,
                        e["max_hp"] / 80,
                        e["block"] / 20,
                        attack / 20,
                        hits / 4,
                        e["consecutive"] / 4,
                    ],
                )
            )
            rows.extend(entity(i, "epower", k, "", [v / 10]) for k, v in e["powers"])
        return rows


def card_table(cards):
    return [
        (
            c["kind"],
            repr(
                (
                    c["card_type"],
                    c["target"],
                    c["cost_modifiers"],
                    c["enchantments"],
                    c["variables"],
                    c["affliction"],
                    c["keywords"],
                    c["tags"],
                )
            ),
            (
                c["level"],
                c["cost"] / 4,
                c["base_cost"] / 4,
                c["damage"] / 20,
                c["block"] / 20,
                c["replay"] / 4,
            ),
        )
        for c in cards
    ]


def load(split, inv, limit):
    boards = []
    labels = []
    meta = []
    fights = []
    worlds = set()
    for p in sorted((DATA / split).glob("*.json.gz")):
        for w in loads(gzip.decompress(p.read_bytes())):
            cards = card_table(w["cards"])
            for f in w["settled"]:
                worlds.add(w["world"])
                fights.append((w["world"], f["entry_step"]))
                for step, b in f["cs"]:
                    boards.append(inv.board(b, f["deck"], cards))
                    labels.append(b["hp"] - f["hp"])
                    meta.append(
                        (
                            w["world"],
                            f["entry_step"],
                            step,
                            f["room"],
                            f["enc"],
                            b["hp"],
                            b["round"],
                            len(f["deck"]),
                            f["potions"],
                            len(f["before"][3]),
                        )
                    )
                if len(fights) == limit:
                    return boards, labels, meta, fights
    return boards, labels, meta, fights
