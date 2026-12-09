"""Frozen sample manifests and shared BV64 tensor assembly."""
from collections import Counter, defaultdict
import gzip
import json

import numpy as np
import torch

from bs_paths import OUT, open_pin, read, sha
from bv_features import Codec, fingerprint, slug
from enemy_features import registry

POPULATIONS = ("BV1-train", "OV2-natural", "OV2-assay", "BS3-new")
MIX = (.12, .32, .10, .46)
POOL_ALIAS = {"BS3-natural":"OV2-natural", "BS3-assay":"OV2-assay"}


def mechanisms(s):
    cards={c["kind"] for c in s["deck"]}
    relics={r[0] for r in s["relics"]}
    return {
        "exhaust": bool(cards & {"FeelNoPain","DarkEmbraceCard","Corruption"} or "CharonsAshes" in relics)
            and bool(cards & {"BurningPact","SecondWind","TrueGrit","Severance"}),
        "HP_loss": "Rupture" in cards and bool(cards & {"Hemokinesis","Bloodletting","Offering"}),
        "strength_multihit": bool(cards & {"Inflame","SpotWeakness","LimitBreak"})
            and bool(cards & {"SwordBoomerang","Pummel","Whirlwind"}),
        "energy_draw_or_cost": bool(cards & {"Offering","Bloodletting","SeeingRed","Sentinel"})
            and bool(cards & {"PommelStrike","BurningPact","DarkEmbraceCard"} or "SneckoEye" in relics),
        "block_growth": bool(cards & {"Barricade","Juggernaut","BodySlam"})
            and bool(cards & {"Entrench","Impervious","SecondWind","FlameBarrier"}),
    }


def fast(ref):
    path = open_pin(ref)
    data = path.read_bytes()
    if path.suffix == ".gz":
        data = gzip.decompress(data)
    return json.loads(data)


def battle_records(receipt):
    for part in receipt["shards"]:
        yield from fast(part["labels"])


def train_rows(probe=False):
    yield from fast(read(OUT / "reuse-bv1.json")["labels"])
    ov2 = read(OUT / "reuse-ov2.json")["shards"]
    for shard in (ov2[:8] if probe else ov2):
        for world in fast(shard["file"]):
            yield from world["labels"]
    for row in battle_records(read(OUT / "battle-pilot.json")):
        yield row | {"population":"BS3-new"}
    if not probe:
        for ledger in ("production-progress.json","supplement-progress.json"):
            if (OUT/ledger).exists():
                production=read(OUT/ledger)
                assert production["stop"] not in ("running","systemic_native_error")
                for part in production["batches"]:
                    for row in battle_records(part):
                        yield row | {"population":"BS3-new"}
        extension=OUT/"training-world-progress.json"
        if extension.exists():
            ledger=read(extension)
            assert ledger["stop"]!="running"
            for block in ledger["batches"]:
                for record in fast(block["file"])["results"]:
                    yield from record.get("labels",())


class Pack:
    def __init__(self, records, device, keep_meta=False):
        start = {}; queries = {}
        codec = Codec()
        self.meta = []
        self.rows = []
        self.groups = defaultdict(lambda:defaultdict(list))
        coverage = defaultdict(Counter)
        coverage_builds = defaultdict(lambda: defaultdict(set))
        coverage_worlds = defaultdict(lambda: defaultdict(set))
        archetypes = {}
        fingerprints = {}
        for row in records:
            s, enc, h = row["public"], row["enc"], row["h"]
            assert 1 <= h <= s["max"] and s["act"] == 1 and s["ascension"] == 10
            expected = registry()[enc]
            assert expected["region"].lower()==s["region"].lower()
            if expected["tier"]=="Boss":
                assert enc==s["boss"]
            if expected["tier"] in ("Weak", "Normal"):
                assert (s["monster_visits"]<3)==(expected["tier"]=="Weak")
            build = slug((s["deck"],s["relics"],s["potions"],s["potion_slots"]))
            if build not in start:
                start[build] = codec.add_build(s)
            b = start[build]
            if b not in archetypes:
                archetypes[b]=mechanisms(s)
            identity=(b,s["max"],s["belt"])
            if identity not in fingerprints:
                fingerprints[identity]=fingerprint(s)
            q = (b,enc,h,s["max"],s["gold"],s["belt"],s["region"])
            if q not in queries:
                queries[q] = codec.add_query(s, enc, "actual" if h < s["max"] else "full", h, row["room"])
            i = len(self.rows)
            population=POOL_ALIAS.get(row["population"],row["population"])
            if population in POPULATIONS:
                self.groups[population][row["seed"]].append(i)
            count=coverage[row["population"]]
            count["room/"+row["room"]]+=1
            count["hp/"+("under_40pct" if h/s["max"]<.4 else "full" if h==s["max"] else "other")]+=1
            count["stage/"+("early" if s["floor"]<=5 else "middle" if s["floor"]<=10 else "late")]+=1
            count["verified_progress"]+=row["progress"] is not None
            count["targeted_qualified_combination"]+=bool(row.get("rare"))
            for name, has_components in archetypes[b].items():
                count["mechanism/"+name]+=has_components
                if has_components:
                    coverage_builds[row["population"]][name].add(fingerprints[identity])
                    coverage_worlds[row["population"]][name].add(row["seed"])
            self.rows.append((b,queries[q],row["death"],h,row["y"],row["progress"] or 0.,row["progress"] is not None))
            if keep_meta:
                self.meta.append({k:v for k,v in row.items() if k != "public"} |
                                 dict(floor=s["floor"],max_hp=s["max"],region=s["region"],card_count=len(s["deck"]),
                                      cards=sorted({c["kind"] for c in s["deck"]})))
        packed = np.asarray(self.rows,np.float64)
        self.build = torch.from_numpy(packed[:,0].astype(np.int64)).to(device)
        self.query = torch.from_numpy(packed[:,1].astype(np.int64)).to(device)
        self.expected = torch.from_numpy(packed[:,2:].astype(np.float32)).to(device)
        self.features = codec.arrays(device)
        self.device = device
        self.stats = dict(rows=len(self.rows), build_encodings=len(codec.builds), query_encodings=len(codec.queries),
                          construction_fingerprints=len(set(fingerprints.values())),
                          populations={k:sum(map(len,g.values())) for k,g in self.groups.items()},
                          source_worlds=len(set().union(*(set(g) for g in self.groups.values()))),
                          coverage={k:dict(v) for k,v in coverage.items()},
                          mechanism_builds={k:{m:len(s) for m,s in v.items()} for k,v in coverage_builds.items()},
                          mechanism_worlds={k:{m:len(s) for m,s in v.items()} for k,v in coverage_worlds.items()})
        self.rows = len(self.rows)

    def batch(self, ix):
        return self.features.builds(self.build[ix]), self.features.queries(self.query[ix]), tuple(self.expected[ix].T)

    @torch.inference_mode()
    def predict(self, net):
        net.eval()
        result=[]
        for ix in torch.arange(self.rows,device=self.device).split(512):
            build,query,_ = self.batch(ix)
            result.append(net(build,query).cpu().numpy())
        return np.concatenate(result)


class Sampler:
    def __init__(self, pack, seed):
        self.rng = np.random.default_rng(seed)
        self.groups = [list(pack.groups[k].values()) for k in POPULATIONS]
        assert all(self.groups)

    def take(self, n):
        result=[]
        for number,g in zip(self.rng.multinomial(n,MIX),self.groups,strict=True):
            choices = self.rng.integers(len(g),size=number)
            offsets = self.rng.random(number)
            result.extend(g[i][int(u*len(g[i]))] for i,u in zip(choices,offsets,strict=True))
        return self.rng.permutation(result)


def panel(role, device, sealed=False):
    if role in ("confirm", "marginal", "relic"):
        assert sealed, "Confirmation predictions are sealed until final model selection"
        seal = read(OUT / "model-sealed.json")
        assert sha(OUT / "training-freeze.json") == seal["freeze"]
        assert sha(OUT/f"battle-plan-{role}.json.gz") == seal["panels"][role]
    results = read(OUT / f"battle-{role}.json")
    assert sha(OUT/f"battle-plan-{role}.json.gz") == results["plan"]
    return Pack(battle_records(results),device,keep_meta=True)
