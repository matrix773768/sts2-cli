"""Accept the public Hive build encoding against inherited and new FULL native Queries."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from time import perf_counter

import numpy as np
import torch

from act2_adapt_job import HISTORY, POLICY, PRIOR, ROOT, open_pin, output, pin, read, save, sha
from act2_query import Standard
from native22 import Proof, p
from official20 import ARM
from bv_features import fingerprint
from bv_hive import CONTEXT, SCHEMA, HiveCatalogue, HiveCodec, OBJECTIVES, boss_progress, project_public
from infer_bv import Predictor

NEW_CONTEXTS = ("Boss/THE_INSATIABLE_BOSS", "Elite/DECIMILLIPEDE_ELITE", "Weak/BOWLBUGS_WEAK",
                "Weak/TUNNELER_WEAK", "Normal/BOWLBUGS_NORMAL", "Normal/EXOSKELETONS_NORMAL")


def cases(atlas):
    for name in NEW_CONTEXTS:
        witness = atlas[name]
        seed = witness["seed"]
        source = witness["outside_entry"]
        encounter = witness["entry"]["enc"]
        assert source["act"] == 2 and witness["native_entry_action"].startswith("Move {")
        key = int.from_bytes(sha256(f"rep22-act2-1/bv-hive/{seed}/{encounter}".encode()).digest()[:8], "little")
        for hp in ("full", "actual", max(1, source["max"]//3)):
            yield dict(seed=seed, source=source, tier=name.split("/")[0], natural_entry=witness["entry"],
                       query=dict(act2_standard=True, prefix=witness["prefix"][:-1], enc=encounter, hp=hp, key=key))


def inspect(client, case):
    got, = client.check([p.full(case["seed"], outer_inspect=case["query"]["prefix"])])
    inspection = got["outer_inspect"]
    source = inspection["source"]
    assert source["act"] == 2 and source["region"] == "HIVE" and source["weak_limit"] == 2
    assert inspection["pool"]["boss"] == source["boss"] and source["boss"] in OBJECTIVES
    original = case["source"]
    for k in ("deck", "relics", "potions", "potion_slots", "belt", "hp", "max", "gold", "ascension",
              "floor", "act", "monster_visits", "elite_visits"):
        assert source[k] == original[k], (k, source[k], original[k])
    return source, inspection["pool"]


def requested_hp(public, query):
    if query["hp"] == "full":
        return public["max"]
    if query["hp"] == "actual":
        return public["hp"]
    return query["hp"]


def roll_new(lab, case):
    seed, q = case["seed"], case["query"]
    world, data = lab.collect_battle(seed, q, ARM)
    lab.check.cache = True
    lab.check.receipts.clear()
    verified = lab.prove_battle(seed, q, ARM, world, data)
    assert verified["verified"], verified.get("failure")
    return dict(case=case, proof=verified, meters=lab.check.receipts.copy())


def probe_progress(client, case, proof):
    enc = case["query"]["enc"]
    q = dict(case["query"], rep22_progress=True)
    rebuilt, = client.check([p.full(case["seed"], task="C", open=True, outer_query=q, paired_audit=proof["actions"])])
    original = proof["actual_proof"]
    assert rebuilt["status"] == original["status"] == "verified"
    for key, original_value in original.items():
        assert rebuilt[key] == original_value, key
    start = original["outer_root"]["initial"]["board"]["enemies"]
    names = lambda s: s.removeprefix('MonsterId("').removesuffix('")')
    opening = [[names(e["kind"]), e["hp"], e["max_hp"]] for e in start]
    ending = rebuilt.get("ov_enemies", [])
    status = "BattleVictory" if proof["win"] else "Death"
    z = boss_progress(enc, opening, ending, status)
    return dict(encounter=enc, opening=opening, ending=ending, Z=z, status=status, proof=rebuilt)


def verify_query(codec, case, public, pool, proof):
    assert proof["verified"]
    query = case["query"]
    enc = query["enc"]
    hp = requested_hp(public, query)
    tier = codec.catalogue.resolve(public, enc, hp)
    assert enc == pool["boss"] if tier == "Boss" else enc in pool[tier.lower()]
    start = proof["entry"]
    assert start["encounter"] == enc and start["room"] == tier, (start["room"], tier)
    assert start["entry_hp"] == hp
    assert start["source"]["act"] == start["entered"]["act"] == 2
    assert fingerprint(start["source"]) == fingerprint(start["entered"]) == fingerprint(public)
    for field in ("instances", "native_counters"):
        assert start["source"][field] == public[field]
    # The standardized requested HP is the run HP before combat-init relic effects.
    ids = codec.add(public, enc, hp)
    return dict(index=ids, tier=tier, requested_hp=hp, public_combat_hp=start["initial"]["board"]["hp"],
                encounter=enc, map_boss=public["boss"], query_build=codec.query_build[ids])


def catalogue_summary(catalogue):
    result = {}
    for encounter, row in catalogue.entries.items():
        hp = defaultdict(list)
        powers = Counter()
        lineups = Counter()
        for lineup in row["worlds"]:
            lineups["/".join(e["species"] for e in lineup)] += 1
            for e in lineup:
                hp[e["species"]].append(e["max_hp"])
                powers.update(s for s, _ in e["powers"])
                assert row["graphs"][e["graph"]].get(e["opening"]) is not None
        result[encounter] = dict(tier=row["tier"], hp_range={k: [min(v), max(v)] for k,v in hp.items()},
                                 lineups=dict(lineups), powers=dict(powers), graphs=len(row["graphs"]),
                                 random_lineup=row["random_lineup"])
    return result


def negative_checks(codec, source):
    catalogue = codec.catalogue
    hp = source["hp"]
    map_boss = source["boss"]
    other = next(x for x in OBJECTIVES if x != map_boss)
    weak = next(e for e,r in catalogue.entries.items() if r["tier"] == "Weak")
    normal = next(e for e,r in catalogue.entries.items() if r["tier"] == "Normal")
    tests = [(source | {"act": 1}, map_boss, hp), (source | {"region": "Overgrowth"}, map_boss, hp),
             (source, other, hp), (source, map_boss, 0), (source, map_boss, True),
             (source, "VANTOM_BOSS", hp), (source | {"monster_visits": 2}, weak, hp),
             (source | {"monster_visits": 1}, normal, hp)]
    results = []
    for ctx, enc, value in tests:
        try:
            catalogue.resolve(ctx, enc, value)
        except ValueError as exc:
            results.append(str(exc))
        else:
            raise AssertionError((enc, value))
    assert project_public(source | {"future_rng": "private", "hidden_draw": ["sentinel"]}) == project_public(source)
    assert catalogue.resolve(source | {"monster_visits": 1}, weak, hp) == "Weak"
    assert catalogue.resolve(source | {"monster_visits": 2}, normal, hp) == "Normal"
    return results


def act1_regression(inspector):
    item, = inspector.check([p.full(4022700000, outer_inspect=[])])
    original = item["outer_inspect"]
    source = original["source"]
    assert source["act"] == 1
    enc = original["pool"]["weak"][0]
    query = dict(encounter=enc, hp=source["hp"])
    pred, = Predictor().score(source, [query])
    assert 0 <= pred["death_probability"] <= 1 and np.isfinite(pred["expected_terminal_hp"])
    return pred


def main():
    arg = ArgumentParser(description=__doc__)
    arg.add_argument("--build", default="hive-native-v1")
    arg.add_argument("--progress", default="hive-progress-v1")
    cli = arg.parse_args()
    begin = perf_counter()
    torch.set_num_threads(1)
    artifact = read(ROOT/cli.build/"artifact.json")
    progress = read(ROOT/cli.progress/"artifact.json")
    assert progress["parent"] == pin(ROOT/cli.build/"artifact.json")
    old = read(HISTORY/"native-query-v4/artifact.json")
    inherited = HISTORY/"act2-query-v2/queries.json.gz"
    atlas = HISTORY/"confirm-analysis-v1/act2-natural-atlas.json.gz"
    approved = {e["path"]: e for e in read(PRIOR/"external-index.json")}
    assert all(approved[pin(f)["path"]] == pin(f) for f in (atlas, inherited))
    existing = read(inherited)
    new_cases = list(cases(read(atlas)))
    save(output()/"plan.json.gz", dict(schema=SCHEMA, inherited=pin(inherited), atlas=pin(atlas), new_cases=new_cases,
         policy=sha(POLICY), backend=pin(ROOT/cli.build/"artifact.json"), progress=progress["binary"], validation="FULL"))
    raw = read(open_pin(artifact["export"]["catalogue"]))
    codec = HiveCodec(HiveCatalogue(raw))
    lab = Standard(output(), open_pin(old["binary"]), open_pin(old["act2_proof"]["binary"]))
    inspector = Proof(open_pin(artifact["inspect"]["binary"]), False)
    progress_proof = Proof(open_pin(progress["binary"]), False)
    results = []
    contexts = {}
    try:
        for i, case in enumerate([r["case"] for r in existing]+new_cases):
            record = existing[i] if i < len(existing) else roll_new(lab, case)
            proof = record["proof"]
            key = case["seed"], tuple(case["query"]["prefix"])
            if key not in contexts:
                contexts[key] = inspect(inspector, case)
            public, pool = contexts[key]
            encoded = verify_query(codec, case, public, pool, proof)
            witness = probe_progress(progress_proof, case, proof) if encoded["tier"] == "Boss" else None
            item = dict(record=record, encoded=encoded, public=project_public(public), progress=witness,
                        inherited=i < len(existing))
            save(output()/"completed"/f"{i:03}.json.gz", item)
            results.append(encoded | {"inherited": item["inherited"], "status": proof["status"],
                         "Z": witness["Z"] if witness else None, "receipt": pin(output()/"completed"/f"{i:03}.json.gz")})
            print(i+1, encoded["encounter"], encoded["requested_hp"], proof["status"], flush=True)
        neg = negative_checks(codec, next(iter(contexts.values()))[0])
        act1 = act1_regression(inspector)
    finally:
        progress_proof.close()
        inspector.close()
        lab.close()
    packed = codec.hive_arrays()
    tensors = {k: v.cpu().numpy() for k,v in vars(packed.tensors).items()}
    tensors.update(query_build=packed.query_build, map_boss=packed.map_boss_token)
    assert tensors["ctx"].shape == (len(results), len(CONTEXT))
    for i in range(0, len(results), 3):
        assert len(set(packed.query_build[i:i+3])) == 1
        assert np.ptp(tensors["ctx"][i:i+3, 0]) > 0
    np.savez_compressed(output()/"batch.npz", **tensors)
    save(output()/"catalogue-summary.json", catalogue_summary(codec.catalogue))
    save(output()/"result.json", dict(schema=SCHEMA, validation="FULL", queries=results, negatives=neg,
         act1_regression=act1, native_catalogue=artifact["export"]["catalogue"], catalogue_summary=pin(output()/"catalogue-summary.json"),
         build_count=len(packed.tensors.ids), query_count=len(results), context=CONTEXT, tensor_shapes={k: list(v.shape) for k,v in tensors.items()},
         tensors=pin(output()/"batch.npz"), wall_s=perf_counter()-begin))


if __name__ == "__main__":
    main()
