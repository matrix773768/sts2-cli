"""Versioned Act II BuildValue inputs. Encodes public facts for future learning."""
from collections import Counter
from dataclasses import dataclass

import numpy as np

from bv_features import Batch, Codec, PUBLIC_FEATURES, fingerprint
from enemy_features import encode_entry
from semantics import token

SCHEMA = "rep22-hive-bv64-input-v1"
CONTEXT = ("hp/100", "max_hp/100", "hp/max_hp", "gold/250", "belt/4", "ascension/10",
           "act/3", "ordinary_visits/8", "elite_visits/3", "weak_tier", "normal_tier", "elite_tier", "boss_tier")
TIER = ("Weak", "Normal", "Elite", "Boss")
FOCUS = {
    "KnowledgeDemon": ("ponder_heal_and_curse_counter", (1, 1, 0, 0, 0), None),
    "TheInsatiable": ("sandpit_and_frantic_escape", (1, 0, 0, 1, 0), None),
    "Crusher": ("kaiser_required_left", (0, 0, 0, 0, 1), None),
    "Rocket": ("kaiser_required_right", (0, 0, 0, 0, 1), None),
}
OBJECTIVES = {"KNOWLEDGE_DEMON_BOSS": ("KnowledgeDemon",), "THE_INSATIABLE_BOSS": ("TheInsatiable",),
              "KAISER_CRAB_BOSS": ("Crusher", "Rocket")}
REQUIRED = (*PUBLIC_FEATURES, "boss", "hp", "monster_visits", "elite_visits", "weak_limit")


def project_public(native):
    """Use the designated native inspector's public construction and actual map context."""
    return {k: native[k] for k in REQUIRED}


class HiveCatalogue:
    def __init__(self, raw):
        assert (raw["version"], raw["act"], raw["region"], raw["ascension"], raw["weak_limit"]) == (
            "0.113.0", 2, "HIVE", 10, 2)
        assert Counter(r["tier"] for r in raw["entries"].values()) == dict(zip(TIER, (4, 11, 3, 3), strict=True))
        self.entries = raw["entries"]
        self.weak_limit = raw["weak_limit"]
        self.priors = {}

    def resolve(self, public, encounter, hp):
        if (public["act"], public["region"], public["ascension"], public["weak_limit"]) != (2, "HIVE", 10, self.weak_limit):
            raise ValueError("Hive v1 requires a public Ironclad A10 Act II context")
        if public["boss"] not in OBJECTIVES:
            raise ValueError("The real visible Hive map Boss is required")
        if type(hp) is not int or not 1 <= hp <= public["max"]:
            raise ValueError("HP is outside the true max-HP interval")
        counts = [public["monster_visits"], public["elite_visits"]]
        if any(type(v) is not int or v < 0 for v in counts):
            raise ValueError("Current act encounter counts must be nonnegative integers")
        if encounter not in self.entries:
            raise ValueError("The encounter is outside the Hive catalogue")
        tier = self.entries[encounter]["tier"]
        if tier == "Boss" and encounter != public["boss"]:
            raise ValueError("Boss request differs from the visible map Boss")
        if tier in ("Weak", "Normal") and (tier == "Weak") != (counts[0] < self.weak_limit):
            raise ValueError("Ordinary tier differs from the native Hive threshold")
        return tier

    def enemy(self, encounter):
        if encounter not in self.priors:
            self.priors[encounter] = encode_entry(self.entries[encounter], FOCUS)
        return self.priors[encounter]


@dataclass
class HiveBatch:
    tensors: Batch
    query_build: np.ndarray
    map_boss_token: np.ndarray
    schema: str = SCHEMA


class HiveCodec(Codec):
    """Same deck/inventory axes as BV64, with a separate Hive context and enemy vocabulary."""
    def __init__(self, catalogue):
        super().__init__()
        self.catalogue = catalogue
        self.build_ids = {}
        self.query_build = []
        self.map_boss = []

    def add(self, public, encounter, hp):
        s = project_public(public)
        tier = self.catalogue.resolve(s, encounter, hp)
        identity = fingerprint(s)
        if identity not in self.build_ids:
            self.build_ids[identity] = self.add_build(s)
        e_t, e_n, roster = self.catalogue.enemy(encounter)
        values = [hp/100, s["max"]/100, hp/s["max"], s["gold"]/250, s["belt"]/4, s["ascension"]/10,
                  s["act"]/3, s["monster_visits"]/8, s["elite_visits"]/3, *[float(tier == t) for t in TIER]]
        self.queries.append((token("encounter/"+encounter), e_t, e_n, roster, np.asarray(values, dtype=np.float32)))
        self.query_build.append(self.build_ids[identity])
        self.map_boss.append(token("act2-map-boss/"+s["boss"]))
        return len(self.queries)-1

    def hive_arrays(self, device="cpu"):
        return HiveBatch(self.arrays(device), np.asarray(self.query_build, dtype=np.int32),
                         np.asarray(self.map_boss, dtype=np.int32))


def boss_progress(encounter, opening, ending, outcome):
    """Net remaining HP over the verified objectives. A native victory receives exactly one."""
    required = Counter(OBJECTIVES[encounter])
    if outcome not in ("BattleVictory", "Death"):
        return None
    first = [row for row in opening if row[0] in required]
    assert Counter(row[0] for row in first) == required
    assert all(0 < hp <= cap for _, hp, cap in first)
    if outcome == "BattleVictory":
        return 1.0
    last = [row for row in ending if row[0] in required]
    if Counter(row[0] for row in last) != required:
        return None
    if any(row[0] not in required and row[0] != "Wuppy" for row in ending):
        return None
    if {name: cap for name, _, cap in last} != {name: cap for name, _, cap in first}:
        return None  # A new objective phase or replacement requires a versioned scoring rule.
    assert all(0 <= hp <= cap for _, hp, cap in last)
    total = sum(cap for _, _, cap in first)
    remaining = sum(hp for _, hp, _ in last)
    return 1 - max(1, remaining)/total
