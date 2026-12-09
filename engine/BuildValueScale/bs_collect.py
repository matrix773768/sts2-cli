"""Produce native standard battle labels from independently locked public prefixes."""
from argparse import ArgumentParser
import atexit
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter, time
import traceback

from bs_paths import ARM, DOMAINS, OUT, RAW, deadline, open_pin, pin, read, save, sha
from bs_reuse import key, label, pick_fields
from bs_boss import verified_boss
from runtime20 import Lab
from ov_collect import ObservedNative, Research, BEHAVIOR
from native22 import Proof

PANEL_N = {"dev": 96, "confirm": 128, "marginal": 64}
LAB = None


class StandardLab(Lab):
    def __init__(self):
        import official20
        official20.RAW = RAW / "standard-runtime"
        super().__init__()
        self.lab.close()
        self.check.close()
        self.lab = ObservedNative(open_pin(read(OUT / "native-collector.json")["binary"]), True)
        self.check = Proof(open_pin(read(OUT / "native-proof.json")["binary"]), False)


def init_lab():
    global LAB
    LAB = StandardLab()
    atexit.register(lambda: LAB.close())


def restore_path(role, seed):
    return RAW / "fresh" / role / f"{seed}.json.gz"


def init_source():
    import ov_collect
    global LAB
    ov_collect.RAW = RAW / "source-runtime"
    LAB = Research()
    atexit.register(lambda: LAB.close())


def source_plan():
    rows = {}
    for role, n in PANEL_N.items():
        base, capacity = DOMAINS[role]
        assert n <= capacity
        rows[role] = [dict(role=role, seed=base+i, index=i, epsilon=BEHAVIOR[i % 4],
                           explore_key=key(role,"behavior",i), boss_key=key(role,"terminal",i)) for i in range(n)]
    return rows


def source_chunk(chunk):
    results = []
    for spec in chunk:
        role, seed = spec["role"], spec["seed"]
        raw = restore_path(role, seed)
        if raw.exists():
            assert read(raw)["spec"] == spec
        else:
            record = LAB.trajectory(spec)
            assert record["verified"]
            save(raw, record)
        results.append(dict(spec=spec, file=pin(raw)))
    return results


def fresh():
    path = OUT / "fresh-world-plan.json"
    plans = source_plan()
    if path.exists():
        assert read(path) == plans
    else:
        save(path, plans)
    begin = perf_counter()
    packed = [r for group in plans.values() for r in group]
    jobs = [packed[i:i+4] for i in range(0, len(packed), 4)]
    with ProcessPoolExecutor(max_workers=6, initializer=init_source) as pool:
        groups = list(pool.map(source_chunk, jobs, chunksize=1))
    sources = [x for group in groups for x in group]
    assert len(sources) == len(packed)
    save(OUT / "fresh-sources.json", dict(plan=sha(path), pins=sources, walls=perf_counter()-begin))
    print("independent natural worlds are archived", len(sources), perf_counter()-begin, flush=True)


def task(seed, prefix, public, enc, h, role, ident, sample, **meta):
    return dict(seed=seed, prefix=prefix, public=public, enc=enc, h=h, role=role, id=ident, key=sample, **meta)


def one(job):
    from enemy_features import registry
    enc = job["enc"]
    boss = registry()[enc]["tier"] == "Boss"
    q = dict(prefix=job["prefix"], hp=job["h"], enc=enc, key=job["key"], bs_progress=boss)
    data = LAB.battle(job["seed"], q, ARM)
    if not data["verified"]:
        assert data.get("physical_prefix_verified") is True
        return data, None
    source = data["entry"]["source"]
    assert pick_fields(source) == job["public"], (job["id"], "natural prefix did not recover the locked public build")
    assert data["entry"]["entry_hp"] == job["h"] and not data["invalid"]
    z = None
    if boss:
        actual = data["actual_proof"].get("bs_remaining", [])
        assert actual == LAB.lab.latest.get("bs_remaining", [])
        z = verified_boss(enc, data["entry"], actual, data["win"])
    clean = label(job["seed"], source, enc, job["h"], data["hp"], "BS3-"+job["role"], job["id"], z)
    clean.update({k: job[k] for k in ("unit", "view", "condition", "fold", "kind", "rare") if k in job})
    return data, clean


def chunk(work):
    global LAB
    batch, group, rows, limit = work
    role = rows[0]["role"]
    raw = RAW / "battles" / role / f"{batch:05d}-{group:03d}.json.gz"
    index = raw.with_suffix(".receipt.json")
    if index.exists():
        stored = read(index)
        assert stored["planned"] == [r["id"] for r in rows]
        for k in ("labels", "native"):
            open_pin(stored[k])
        return stored
    proofs = []
    successful = []
    counts = Counter()
    times = Counter()
    began = perf_counter()
    for job in rows:
        if time() >= limit:
            break
        try:
            result, value = one(job)
        except Exception:
            counts["engine_error"] += 1
            proofs.append(dict(job=job, error=traceback.format_exc()))
            LAB.close()
            if counts["engine_error"] >= 3:
                break
            LAB = StandardLab()
            continue
        proofs.append(dict(job=job, evidence=result))
        counts["verified" if value else "unresolved/"+result["status"]] += 1
        times["battle"] += result["seconds"]
        times["proof"] += result["proof_s"]
        if value is not None:
            successful.append(value)
    if not proofs:
        return None
    compact = raw.with_suffix(".labels.json.gz")
    save(raw, proofs)
    save(compact, successful)
    receipt = dict(batch=batch, group=group, role=role, planned=[r["id"] for r in rows], attempted=len(proofs),
                   counts=counts, seconds=times, wall_s=perf_counter()-began, labels=pin(compact), native=pin(raw))
    save(index, receipt)
    return receipt


def produce_batch(pool, batch, items, limit, chunk_size=20):
    began = perf_counter()
    jobs = [(batch, i//chunk_size, items[i:i+chunk_size], limit) for i in range(0,len(items),chunk_size)]
    rows = [r for r in pool.map(chunk, jobs, chunksize=1) if r is not None]
    counts, seconds = Counter(), Counter()
    for r in rows:
        counts.update(r["counts"])
        seconds.update(r["seconds"])
    return dict(batch=batch, role=items[0]["role"], planned=len(items), attempted=sum(r["attempted"] for r in rows),
                counts=counts, seconds=seconds, wall_s=perf_counter()-began, shards=rows)


def planned(role, n):
    from bs_plans import panel_items, pilot_items
    if role == "pilot":
        return pilot_items(n)
    return panel_items(role)


def stage(role, n, lanes):
    items = planned(role, n)
    plan = OUT / f"battle-plan-{role}.json.gz"
    if plan.exists():
        assert read(plan) == items
    else:
        save(plan, items)
    batch = 0
    limit = deadline("data_latest")
    with ProcessPoolExecutor(max_workers=lanes, initializer=init_lab) as pool:
        receipt = produce_batch(pool, batch, items, limit, 8 if role == "pilot" else 24)
    receipt["plan"] = sha(plan)
    save(OUT / f"battle-{role}.json", receipt)
    print(role, receipt["counts"], receipt["wall_s"], flush=True)
    if receipt["counts"].get("engine_error",0) >= 3:
        raise RuntimeError((role, "systemic native proof or entry exception", receipt["counts"]))


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("role", choices=("fresh", "pilot", "dev", "confirm", "marginal", "relic", "train", "supplement"))
    cli.add_argument("--count", type=int, default=192)
    cli.add_argument("--lanes", type=int, default=8)
    args = cli.parse_args()
    if args.role == "fresh":
        fresh()
    elif args.role in ("train","supplement"):
        from bs_plans import stream
        stream(args.lanes,args.role=="supplement")
    else:
        stage(args.role, args.count, args.lanes)
