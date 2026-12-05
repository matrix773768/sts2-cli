"""Check or index atoms that already passed the independent native tape replay."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import math
import statistics
import time

import orjson

from prod_paths import HERE, OUT, checked, read, sha, split, write
from selection import NEAR_HP
from corpus import pinned


def payloads(receipt):
    return {kind: read(checked(ref)) for kind, ref in receipt["proofs"].items()}


def proof_status(value):
    proof = value["proof"]
    assert proof["kind"] == "separate-frozen-greedy-force-native"
    assert proof["hp"] == value["hp"] and proof["win"] == value["win"] and proof["potions"] == value["potions"]
    assert proof["hash"] is not None and len(proof["full_tape"]) == len(proof["full_C"]) == 64


def digest(value):
    return sha256(orjson.dumps(value, option=orjson.OPT_SORT_KEYS)).hexdigest()


def verify_indexes(group, natural, point, choices, branches):
    root_step = group["step"]
    start_step, start = natural["C"][point["C_index"]]
    assert start_step == group["natural_c_step"] and point["C"] == start
    assert tuple(a[1] for a in natural["steps"][root_step:start_step+1]) == tuple(point["actions"])
    shared_tape = natural["steps"][:root_step]
    shared_C = [c for c in natural["C"] if c[0] < root_step]
    for option, branch in zip(choices, branches, strict=True):
        full_tape = shared_tape + [[s+root_step, action, kind] for s, action, kind in branch["steps"]]
        full_C = shared_C + [[root_step+len(option["actions"])-1,option["C"]]]
        full_C.extend([s+root_step,c] for s,c in branch["later_C"])
        assert branch["proof"]["full_tape"] == digest(full_tape)
        assert branch["proof"]["full_C"] == digest(full_C)


def board(c):
    assert c.get("terminal") is not True and c["phase"] == "PlayerTurnStart"
    assert not any(k in c for k in ("hidden_draw", "draw_order", "rng", "physical"))
    return c


def profile(rows):
    def n(a, k):
        return sum(e.get(k, 0) for e in a)
    return dict(n=len(rows), death=n(rows,"death"), C=n(rows,"C"),
                entry_mean=n(rows,"entry")/len(rows) if rows else 0,
                hp_mean=n(rows,"hp")/len(rows) if rows else 0)


def audit(stage, deep=False, destination=OUT):
    start = time.perf_counter()
    prog = OUT / f"{stage}-progress.json"
    progress = read(prog)
    identity = progress["identity"]
    natural = defaultdict(list)
    cohorts = defaultdict(Counter)
    worlds = defaultdict(set)
    all_worlds = set()
    admitted_groups = set()
    admitted_starts = set()
    admitted_branches = set()
    paired = defaultdict(list)
    flags = defaultdict(Counter)
    queried = defaultdict(Counter)
    timing, realized, excluded = Counter(), Counter(), Counter()
    encountered, sources = defaultdict(Counter), Counter()
    index, proof_index = [], []
    public_examples = []
    attempted_examples = index_proofs = 0
    natural_keys = set()
    chosen = 0
    for wave in progress["waves"]:
        timing["production_wave_wall_s"] += wave["elapsed"]
        timing["production_worker_write_ns"] += wave["write_ns"]
        for ref in wave["receipts"]:
            receipt = read(checked(ref))
            assert receipt["identity"] == identity
            payload = payloads(receipt)
            assert all(d["identity"] == identity and d["origin"] == receipt["origin"] for d in payload.values())
            entries = payload["natural"]["rows"]
            groups = payload["pairs"]["rows"]
            branches = {b["id"]:b for b in payload["branches"]["rows"]}
            assert receipt["stats"]["complete"] == len(groups)
            assert receipt["stats"]["branch"] == len(branches) == 3 * len(groups)
            assert len(entries) == receipt["stats"]["natural"]
            assert [[e["seed"],e["offset"],e["room"]] for e in entries] == receipt["natural_keys"]
            assert [g["id"] for g in groups] == [g["id"] for g in receipt["groups"]]
            assert all(e["split"] == split(e["seed"]) for e in entries)
            timing.update(receipt["times"])
            by_key = {}
            raw_natural = {}
            complete = Counter(g["natural"] for g in groups)
            for e in entries:
                key = (e["seed"], e["offset"])
                assert key not in natural_keys
                natural_keys.add(key)
                room = e["room"]
                queried[room].update(e["menu_stats"])
                cohorts[room]["attempted"] += 1
                cohorts[room]["with_group"] += bool(complete[e.get("id")])
                cohorts[room]["verified"] += "proof" in e
                cohorts[room]["natural_C"] += e.get("C_count",0)
                cohorts[room]["unverified"] += "proof" not in e
                cohorts[room]["groups_produced"] += complete[e.get("id")]
                cohorts[room]["fresh"] += "legacy" not in e
                cohorts[room]["legacy"] += "legacy" in e
                if e.get("failure"):
                    cohorts[room][e["failure"]] += 1
                if "result" in e:
                    r = e["result"]
                    by_key[e["id"]] = e
                    natural[(room, bool(complete[e["id"]]))].append(dict(entry=e["hp"], hp=r["hp"],
                                                                         death=int(not r["win"]),C=e["C_count"]))
                    if deep and "legacy" in e:
                        source = e["legacy"]
                        r_old = pinned(source["shard"])["records"][source["row"]]
                        assert r_old["verified"] and (r_old["seed"],r_old["offset"]) == key
                        raw_natural[e["id"]] = r_old
                    if "legacy" not in e:
                        raw_natural[e["id"]] = e["natural"]
                        assert e["proof"]["kind"] == "separate-frozen-greedy-force-native"
                        assert (e["proof"]["hp"], e["proof"]["win"], e["proof"]["potions"]) == (r["hp"],r["win"],r["potions"])
                        if deep:
                            for _, c in e["natural"]["C"]:
                                board(c)
                                attempted_examples += 1
                encountered[room][e["enc"]] += 1
            admitted = set(ref["admit"])
            for i, g in enumerate(groups):
                assert len(g["choices"]) == 4 and g["split"] == split(g["seed"])
                a, *bs = g["choices"]
                assert a["category"] == "deployed" and a["record"] == g["natural"]
                e = by_key[g["natural"]]
                assert all(a[k] == e["result"][k] for k in ("hp","win","potions"))
                assert 0 <= a["C_index"] < e["C_count"]
                keys = set()
                sequences = set()
                for choice in g["choices"]:
                    keys.add(orjson.dumps(board(choice["C"]), option=orjson.OPT_SORT_KEYS))
                    sequences.add(tuple(choice["actions"]))
                    assert choice["target"] == choice["C"]["hp"]-choice["hp"]
                assert len(keys) == len(sequences) == 4
                linked = []
                for b in bs:
                    row = branches[b["record"]]
                    assert row["group"] == g["id"] and row["split"] == g["split"]
                    assert [s[1] for s in row["steps"][:len(b["actions"])]] == b["actions"]
                    assert all(k >= len(b["actions"]) for k, _ in row["later_C"])
                    assert all(b[k] == row[k] for k in ("hp","win","potions"))
                    proof_status(row)
                    if deep:
                        for _, c in row["later_C"]:
                            board(c)
                            attempted_examples += 1
                    linked.append(row)
                if deep:
                    verify_indexes(g, raw_natural[g["natural"]], a, bs, linked)
                    index_proofs += len(linked)
                if i not in admitted:
                    excluded[g["room"]] += 1
                    continue
                room = g["room"]
                realized[room] += 1
                all_worlds.add(g["seed"])
                worlds[(room,"all")].add(g["seed"])
                worlds[(room,g["split"])].add(g["seed"])
                cohorts[room][f"{g['split']}_groups"] += 1
                cohorts[room]["branches_admitted"] += len(bs)
                cohorts[room]["later_C"] += sum(len(r["later_C"]) for r in linked)
                cohorts[room]["candidate_C"] += 4
                cohorts[room]["fresh_groups" if "legacy" not in e else "legacy_groups"] += 1
                assert g["id"] not in admitted_groups
                admitted_groups.add(g["id"])
                own = (a["record"], a["C_index"])
                assert own not in admitted_starts
                admitted_starts.add(own)
                assert not any(r["id"] in admitted_branches for r in linked)
                admitted_branches.update(r["id"] for r in linked)
                for b in bs:
                    paired[(room,b["category"])].append(b["hp"]-a["hp"])
                    paired[(room,"all")].append(b["hp"]-a["hp"])
                    flags[room][b["category"]] += 1
                    flags[room]["gap_le_1_5_hp"] += b["gap"] <= NEAR_HP
                    flags[room]["has_mechanism_delta"] += b["mechanisms"] > 0
                    flags[room]["has_resource_delta"] += b["resources"] > 0
                if chosen % 31 == 0 and len(public_examples) < 2048:
                    public_examples.extend((c["C"], e["deck"]) for c in g["choices"])
                chosen += 1
            index.append(dict(ref, origin=receipt["origin"]))
            proof_index.append(dict(commit=ref["path"], tables=receipt["proofs"], roots=len(groups),
                                    natural_count=len(entries), branch_count=len(branches)))
            sources[receipt["origin"].split(":")[0]] += len(entries)
    assert dict(realized) == {k:v for k,v in progress["accepted"].items() if v}
    noise = {}
    for (room, label), data in paired.items():
        sorted_data = sorted(data)
        noise[f"{room}/{label}"] = dict(n=len(data), mean=statistics.mean(data),
           sd=statistics.stdev(data) if len(data)>1 else 0, ties=data.count(0),
           p05=sorted_data[math.floor(.05 * len(data))], p95=sorted_data[math.floor(.95 * len(data))],
           better=sum(x>0 for x in data), worse=sum(x<0 for x in data))
    native_schema_checks = 0
    if deep and public_examples:
        import sys
        sys.path.insert(0, str(HERE.parent / "TemporalValue"))
        from temporal_features import SCHEMA, encode_public
        assert SCHEMA == "sts2.rep12.temporal-c.v1"
        for c,_ in public_examples:
            row = encode_public(c)
            assert row.draw is not None
            native_schema_checks += 1
    results = dict(identity=identity, progress=sha(prog), accepted=dict(realized),
                   cohorts={r:dict(counts) for r,counts in cohorts.items()},
                   paired_hp=noise, category={r:dict(c) for r,c in flags.items()},
                   menu_rejections={r:dict(c) for r,c in queried.items()},
                   selection_bias={f"{r}/{'group' if k else 'no-group'}":profile(v)
                                   for (r,k),v in natural.items()},
                   encounters={r:dict(c) for r,c in encountered.items()},
                   surplus_groups=dict(excluded), active_origin=dict(sources),
                   worlds=dict(total=len(all_worlds), by_label={f"{r}/{k}":len(v) for (r,k),v in worlds.items()}),
                   raw_C_checks=attempted_examples, rebuilt_branch_proof_hashes=index_proofs,
                   temporal_v1_samples=native_schema_checks,
                   clocks=dict(timing), summary_seconds=time.perf_counter()-start)
    if deep:
        for src in progress["sources"]:
            for ref in src["sources"]:
                checked(ref)
        write(destination / "shard-index.json.gz", dict(identity=identity, origin=progress["sources"],
              shards=index, legacy_catalog=sha(OUT/"legacy-catalog.json.gz")), sync=True)
        write(destination / "native-proof-index.json.gz", dict(identity=identity, shards=proof_index), sync=True)
    write(destination / f"{stage}-metrics.json", results, sync=True)
    print(stage, "metrics", results["accepted"], "cohorts", results["cohorts"],
          "wall", results["clocks"]["production_wave_wall_s"], flush=True)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("smoke","pilot","formal"))
    parser.add_argument("--deep", action="store_true")
    args = parser.parse_args()
    audit(args.stage,args.deep)
