"""Generate isolated native source traces and freeze public census and targeted roots."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import islice
from pathlib import Path
import threading
from time import perf_counter, time
import traceback

from paths2 import DOMAINS, OUT, PREVIOUS, RAW, REPO, ROOMS, TARGETS, configure, cutoff, open_pin, pin, read, save, sha
from chance_design import interleave, rank, room
from chance_panel import world_record
from chance_runtime import Proof, Runtime, p
from search_census import root as make_root


def verify_domains():
    old = read(PREVIOUS / "isolation.json")
    for name, expected in old["history"].items():
        assert sha(REPO / name) == expected, name
    previous = read(PREVIOUS / "source-contract.json")["domain"]
    named = {**old["excluded_ranges"], "chance0-independent": (4018100000, 512),
             "chance0-online": (4018200000, 2048), "chance1": previous}
    for label, (start, size) in DOMAINS.items():
        for other, (first, count) in {**named, **DOMAINS}.items():
            if other != label:
                assert start + size <= first or start >= first + count, (label, other)
    return dict(domains=DOMAINS, excluded=named, history=old["history"],
                chance1_source=sha(PREVIOUS / "source-contract.json"))


def is_c(query):
    return not query["count"] and query["fallback"] == "actor"


def mechanism(query):
    barrier = query["reference_barrier"]
    if barrier:
        event, kind = barrier["event"], barrier["binding"]["kind"]
        return f"{event}/{kind}"
    return "nonrandom/" + str(query["stats"].get("reference_stop", "other"))


def phase(query):
    return "opening" if query["turn"] <= 1 else "middle" if query["turn"] <= 4 else "late"


def stratified(eligible, stage, target, excluded):
    buckets = defaultdict(list)
    for fight, q in eligible:
        job = fight["job"]
        if job["seed"] not in excluded:
            buckets[(mechanism(q), phase(q))].append((fight, q))
    for rows in buckets.values():
        rows.sort(key=lambda pair: rank("chance2-target", stage, pair[0]["job"]["seed"],
                                      len(pair[0]["job"]["prefix"]), pair[1]["step"]))
    out = []
    for f, q in interleave([buckets[k] for k in sorted(buckets,
                                  key=lambda k: rank("chance2-group", stage, k))]):
        seed = f["job"]["seed"]
        if seed in excluded:
            continue
        excluded.add(seed)
        out.append(make_root(f, q, stage, mechanism(q)))
        if len(out) == target:
            break
    return out


def chosen_roots(eligible, stage):
    used = set()
    # Reserve the less common room classes first so every panel remains source-disjoint internally.
    order = sorted(ROOMS, key=lambda k: len({f["job"]["seed"] for f, _ in eligible[k]}))
    groups = {k: stratified(eligible[k], stage, TARGETS[stage][k], used) for k in order}
    return interleave([groups[k] for k in ROOMS]), {k: len(groups[k]) for k in ROOMS}


def prepare(stage, limit, lanes):
    proof = verify_domains()
    configure()
    first, size = DOMAINS[stage]
    assert 0 < limit <= size
    local = threading.local()
    workers = []
    records, errors, entrances, representative = [], [], defaultdict(list), []
    eligible = defaultdict(list)
    population, c_population = Counter(), Counter()
    start = perf_counter()

    def one(seed):
        location = RAW / "sources" / stage / f"{seed}.json.gz"
        if not location.exists():
            try:
                if not hasattr(local, "runtime"):
                    local.runtime = Runtime(short=False)
                    local.proof = Proof(p.AUDIT, False)
                    workers.append((local.runtime, local.proof))
                data = world_record(local.runtime, local.proof, seed)
            except Exception:
                data = dict(seed=seed, error=traceback.format_exc())
                if hasattr(local, "runtime"):
                    local.runtime.reset()
            save(location, data)
        return pin(location), read(location)

    try:
        with ThreadPoolExecutor(lanes) as pool:
            for begin in range(first, first + limit, 32):
                if time() + 180 >= cutoff("assignment"):
                    break
                pending = [pool.submit(one, seed) for seed in range(begin, min(begin + 32, first + limit))]
                for future in as_completed(pending):
                    ref, data = future.result()
                    records.append(ref)
                    if "error" in data:
                        errors.append(dict(seed=data["seed"], ref=ref, error=data["error"]))
                        continue
                    for fight in data["fights"]:
                        job = fight["job"]
                        label = room(job)
                        if stage in ("live", "factor"):
                            entrances[label].append(dict(job=job, key=f'{job["seed"]}-{len(job["prefix"])}',
                                                         baseline_actions=fight["actions"]))
                        for q in fight["rows"]:
                            population[label] += 1
                            if is_c(q):
                                c_population[label] += 1
                                if stage in TARGETS:
                                    eligible[label].append((fight, q))
                            if stage == "census":
                                ident = (job["seed"], len(job["prefix"]), q["step"])
                                representative.append((rank("chance2-uniform-query", *ident), fight, q))
                if stage in TARGETS:
                    roots, counts = chosen_roots(eligible, stage)
                    print(stage, len(records), counts, dict(c_population), round(perf_counter()-start), flush=True)
                    if counts == TARGETS[stage]:
                        break
                elif stage in ("live", "factor"):
                    counts = {k: len(v) for k, v in entrances.items()}
                    print(stage, len(records), counts, round(perf_counter()-start), flush=True)
                    rooms = ROOMS if stage == "live" else ROOMS[1:]
                    if all(len(entrances[k]) >= 512 for k in rooms):
                        break
    finally:
        for runtime, audit in workers:
            runtime.close()
            audit.close()

    result = dict(stage=stage, domains=proof, sources=sorted(records, key=lambda r: r["path"]),
                  errors=errors, population=population, c_population=c_population,
                  wall_s=perf_counter()-start)
    if stage in TARGETS:
        result["roots"], result["counts"] = chosen_roots(eligible, stage)
        result["eligible"] = {k: len(eligible[k]) for k in ROOMS}
    elif stage == "census":
        result["roots"] = [make_root(f, q, stage, "representative")
                           for _, f, q in islice(sorted(representative, key=lambda r: r[0]), 256)]
    else:
        rooms = ROOMS if stage == "live" else ROOMS[1:]
        n = min(512, *(len(entrances[k]) for k in rooms))
        result["entries"] = interleave([sorted(entrances[k], key=lambda r: rank(
            "chance2-entrance", stage, r["key"]))[:n] for k in rooms])
        result["per_room"] = n
    path = OUT / f"source-{stage}-{limit}.json.gz"
    if path.exists():
        raise FileExistsError(path)
    save(path, result)
    print(path.name, len(records), len(errors), round(result["wall_s"], 1), flush=True)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("stage", choices=DOMAINS)
    parser.add_argument("limit", type=int)
    parser.add_argument("--lanes", type=int, default=6)
    args = parser.parse_args()
    prepare(args.stage, args.limit, args.lanes)
