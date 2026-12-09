"""Benchmark adapters for unmodified native release binaries and historical inventories."""
import atexit
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from math import ceil
import os
from pathlib import Path
from statistics import fmean, median
import sys
from time import perf_counter, time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "engine/OuterPolicy"))
from op_paths import ASSET, BS, OUT as OP, OV, POLICY, open_pin, read, save, sha

OUTPUT = Path(os.environ["PERF21_OUTPUT"])
MANIFEST = HERE / "panels.json"
VARIANTS = (("Official", "off", "W"), ("OV1", "route", "W"), ("Growth", "route", "W"))
TIERS = ("ordinary", "elite", "boss")
WORLD_FIELDS = ("tape", "settled", "search_log", "ov_end", "rows", "terminal_inventory")
QUOTE_FIELDS = ("b_receipts", "c_receipts")
BATTLE_FIELDS = ("actions", "queries", "entry", "after", "conditional_B", "conditional_C", "actual_proof")
SESSION = None


def identity(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(payload.encode("utf-8")).hexdigest()


def freeze():
    training = read(BS / "production-progress.json")["batches"]
    pilot = read(BS / "battle-pilot.json")
    grouped = defaultdict(list)
    for batch in [pilot, *(training[i] for i in (0, 1, 15, 31, 63))]:
        for shard in batch["shards"]:
            ref = shard["native"]
            for item in read(open_pin(ref)):
                evidence = item.get("evidence", {})
                if not evidence.get("verified"):
                    continue
                job = item["job"]
                room = evidence["entry"]["room"].lower()
                tier = room if room in {"elite", "boss"} else "ordinary"
                hp = "full" if job["h"] == job["public"]["max"] else "low" if 5*job["h"] <= 2*job["public"]["max"] else "other"
                grouped[tier, hp].append(dict(id=job["id"], source=ref, tier=tier, hp=hp,
                    seed=job["seed"], key=job["key"], encounter=job["enc"], deck_size=len(job["public"]["deck"]),
                    prefix_steps=len(job["prefix"]), historical_s=evidence["seconds"],
                    B=len(evidence["conditional_B"]), C=len(evidence["conditional_C"]), longest=evidence["longest"]))
    for pool in grouped.values():
        pool.sort(key=lambda row: identity(row["id"]))
    battle = []
    build = []
    for tier in TIERS:
        pools = [grouped[tier, hp] for hp in ("full", "low", "other")]
        ordered = [pool[i] for i in range(max(map(len, pools))) for pool in pools if i < len(pool)]
        assert len(ordered) >= 32, tier
        battle.extend(ordered[:32])
        build.extend(ordered)
    build = sorted(build, key=lambda row: identity(row["id"]))[:512]
    # Mix tiers at every prefix so smoke runs and concurrency scans are comparable.
    battle = [battle[i + 32*j] for i in range(32) for j in range(3)]
    stress = sorted((r for pool in grouped.values() for r in pool),
                    key=lambda row: (row["longest"], row["C"], row["historical_s"]), reverse=True)[:12]
    runs = []
    for part in read(OP / "play-confirm.json")["parts"]:
        runs.extend(dict(seed=seed, source=part["raw"]) for seed in part["seeds"])
        if len(runs) >= 128:
            break
    legacy = read(OV / "labels-train.json")["index"]
    relabel = [dict(shard=i, worlds=legacy[i]["worlds"], rows=legacy[i]["rows"]) for i in (0, 37, 74, 111, 148, 185)]
    policy = read(POLICY)
    pins = [policy["engine"], policy["jb"], policy["b40"], *policy["outside"].values(),
            *read(OP / "source-lock.json")["models"].values()]
    native = read(OP / "native.json")
    pins += [native["collector"], native["proof"], read(BS / "native-collector.json")["binary"],
             read(BS / "native-proof.json")["binary"]]
    for pin in pins:
        open_pin(pin)
    documents = [OP / name for name in ("play-confirm.json", "source-lock.json", "model-sealed.json", "labels-train.json", "labels-dev.json")]
    documents += [OV / name for name in ("production-train.json", "labels-train.json")]
    documents += [BS / name for name in ("training-probe.json", "reuse-bv1.json", "reuse-ov2.json", "battle-pilot.json")]
    save(OUTPUT / "panels.json", dict(base="475dcacc6a6991fd433441e2fbc8beb512a89e3c", policy=sha(POLICY),
        pins=pins, input_manifests={p.relative_to(REPO).as_posix():sha(p) for p in documents},
        battle=battle, build=build, stress=stress, run=runs[:128], variants=VARIANTS, relabel=relabel,
        learn={"BV64": "bs_data.train_rows(probe=True)", "OV64_train_shards": [0, 37, 74, 111], "OV64_dev_shards": [0], "seed": 20261209}))


def semantic(value):
    if isinstance(value, dict):
        return {str(k): semantic(v) for k, v in value.items() if not (k in {"seconds", "timing", "native_profile", "profile1"}
                    or (isinstance(k,str) and k.endswith(("_ns", "_us", "_s"))))}
    if isinstance(value, (list, tuple)):
        return [semantic(v) for v in value]
    return value


def signatures(value, fields):
    return {k:identity(semantic(value[k])) for k in fields}


def prepared(panel, entries, variants):
    groups = defaultdict(list)
    for row in entries:
        groups[row["source"]["path"]].append(row)
    output = {}
    for group in groups.values():
        prior = read(open_pin(group[0]["source"]))
        if panel == "run":
            index = {r["seed"]:r["arms"] for r in prior}
            for row in group:
                expected = {}
                for name, _, _ in variants:
                    old = index[row["seed"]][name]
                    assert old["verified"]
                    expected[name] = (signatures(old["world"],WORLD_FIELDS) |
                                      signatures(old["result"],QUOTE_FIELDS) | signatures(old,("model_requests",)))
                output[row["seed"]] = row | {"expected":expected}
        else:
            index = {r["job"]["id"]:r for r in prior}
            for row in group:
                old = index[row["id"]]
                output[row["id"]] = row | {"job":old["job"], "expected":signatures(old["evidence"],BATTLE_FIELDS)}
    return [output[row.get("id",row["seed"])] for row in entries]


def session(panel, profile):
    import official20
    import torch
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    if panel == "run":
        import op_play
        op_play.RAW = OUTPUT
        lab = op_play.Lab()
    else:
        import bs_collect
        bs_collect.RAW = OUTPUT
        (OUTPUT / "standard-runtime").mkdir(exist_ok=True)
        lab = bs_collect.StandardLab()
        bs_collect.LAB = lab
        native_run = lab.lab.run

        def capture(*args, **kwargs):
            result = native_run(*args, **kwargs)
            lab.perf_native = result[0].get("profile1")
            lab.perf_host = dict(args[3], C_score={k:dict(lane.clock) for k,lane in lab.lanes.items()})
            return result

        lab.lab.run = capture
    lab.host_profile = profile
    return lab


def init_worker(panel, profile):
    global SESSION
    tick = perf_counter()
    lab = session(panel, profile)
    SESSION = lab, perf_counter() - tick, True
    atexit.register(lab.close)


def work(row, panel, variants):
    global SESSION
    lab, setup_s, cold = SESSION
    SESSION = lab, setup_s, False
    tick = perf_counter()
    if panel == "run":
        receipts = []
        offset = row["seed"] % len(variants)
        for variant in variants[offset:] + variants[:offset]:
            label = variant[0]
            for lane in lab.lanes.values():
                lane.shapes.clear()
            began = perf_counter()
            new = lab.actual(row["seed"], variant)
            d = new["result"]
            w = new["world"]
            elapsed = perf_counter()-began
            actual = signatures(w,WORLD_FIELDS) | signatures(d,QUOTE_FIELDS) | signatures(new,("model_requests",))
            match = {k:v == row["expected"][label][k] for k,v in actual.items()}
            receipts.append(dict(variant=label, verified=new["verified"], match=match, status=w["status"],
                seconds=elapsed, live_s=d["wall_s"], actual_proof_s=d["act_proof_s"],
                B_proof_s=d["b_proof_s"], C_proof_s=d["c_proof_s"], outside_proof_s=new["outside_proof_s"],
                score_s=sum(r["seconds"] for r in new["model_requests"] if r["scores"]),
                searches=query_stats(w["search_log"]), host=d["host"], native=d["native_profile"],
                steps=w["steps"], fights=d["settled"], B=d["b_label_verified"], C=d["c_label_verified"],
                C_shapes={k:[[*shape,n] for shape,n in lane.shapes.items()] for k,lane in lab.lanes.items()},
                signature=identity(actual)))
    else:
        import bs_collect
        for lane in lab.lanes.values():
            lane.shapes.clear()
        result, _ = bs_collect.one(row["job"])
        elapsed = perf_counter()-tick
        actual = signatures(result,BATTLE_FIELDS)
        match = {k:v == row["expected"][k] for k,v in actual.items()}
        receipts = [dict(verified=result["verified"], status=result["status"], match=match,
            seconds=elapsed, live_s=result["seconds"], proof_s=result["proof_s"], host=lab.perf_host, native=lab.perf_native,
            searches=query_stats(result["queries"]), actions=len(result["actions"]),
            B=sum(len(q["samples"]) for q in result["conditional_B"]), C=sum(len(q["samples"]) for q in result["conditional_C"]),
            C_shapes={k:[[*shape,n] for shape,n in lane.shapes.items()] for k,lane in lab.lanes.items()},
            signature=identity(actual))]
    return dict(key=row.get("id", row["seed"]), tier=row.get("tier"), cold=cold,
                setup_s=setup_s if cold else 0, seconds=perf_counter()-tick, receipts=receipts)


def query_stats(rows):
    stats = Counter(roots=len(rows), candidates=sum(q["count"] for q in rows), root_legal_actions=sum(q["legal"] for q in rows))
    for q in rows:
        stats.update({("search_legal_actions" if k == "legal" else k):v for k,v in q["stats"].items() if type(v) is int})
        stats.update({k:q.get(k,0) for k in ("generation_ns", "plan_ns")})
        stats[f"reference_stop/{q['stats'].get('reference_stop','unrecorded')}"] += 1
    return dict(stats)


def distribution(values):
    ordered = sorted(values)
    return dict(n=len(ordered), mean=fmean(ordered), median=median(ordered),
                p95=ordered[ceil(.95*len(ordered))-1], max=ordered[-1]) if ordered else {}


def native(panel, workers, limit, profile, official_only, manifest):
    variants = VARIANTS[:1] if official_only else VARIANTS
    begin = perf_counter()
    entries = prepared(panel, manifest[panel][:limit or None], variants)
    input_s = perf_counter()-begin
    print(f"{panel}: loaded {len(entries)} fixed inputs in {input_s:.2f}s",flush=True)
    execution_start = time()
    start = perf_counter()
    if workers == 1:
        init_worker(panel, profile)
        try:
            rows = [work(row, panel, variants) for row in entries]
        finally:
            SESSION[0].close()
            atexit.unregister(SESSION[0].close)
    else:
        with ProcessPoolExecutor(max_workers=workers, initializer=init_worker, initargs=(panel,profile)) as pool:
            rows = list(pool.map(work, entries, [panel]*len(entries), [variants]*len(entries)))
    wall = perf_counter()-start
    execution_stop = time()
    receipts = [r for row in rows for r in row["receipts"]]
    verified = sum(r["verified"] for r in receipts)
    exact = sum(all(r["match"].values()) for r in receipts)
    save(OUTPUT / "result.json", dict(panel=panel, workers=workers, profile=profile, official_only=official_only,
        manifest=sha(MANIFEST), wall_s=wall, input_s=input_s, execution_epoch=[execution_start,execution_stop],
        verified=verified, exact=exact, attempts=len(receipts), rows=rows,
        latency_s=distribution(r["seconds"] for r in receipts), warm_s=distribution(r["seconds"] for row in rows if not row["cold"] for r in row["receipts"])))
    if verified != len(receipts) or exact != len(receipts):
        raise RuntimeError(f"{panel} verified {verified}/{len(receipts)}, exact {exact}/{len(receipts)}")


def main():
    panel, workers, limit, device, profile, official_only = sys.argv[1:]
    if panel == "freeze":
        freeze()
        return
    manifest = read(MANIFEST)
    assert manifest["policy"] == sha(POLICY)
    for path, digest in manifest["input_manifests"].items():
        assert sha(REPO / path) == digest, path
    if panel in {"battle", "build", "stress", "run"}:
        native(panel, int(workers), int(limit), bool(int(profile)), bool(int(official_only)), manifest)
    else:
        from model_panels import run
        run(panel, int(limit), device, manifest)


if __name__ == "__main__":
    main()
