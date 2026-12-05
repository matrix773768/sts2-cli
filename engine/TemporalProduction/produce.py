"""Pilot, freeze the selection contract, and produce resumable same-root shards."""
import argparse
from collections import Counter
from hashlib import sha256
import multiprocessing as mp
from pathlib import Path
from queue import Empty
from concurrent.futures import ThreadPoolExecutor
import time
import traceback

from prod_paths import ASSET, BASE, FAST, FRESH, HERE, LEARN, OUT, PINS, POLICY, RAW, REPO, ROOMS, checked, cutoff, pin, read, seal, sha, write
from selection import LOW_BUCKET, MAX_PER_FIGHT, NEAR_HP, VERSION
from source_pool import WAVE, SourceSupply

PILOT = 192
TARGET = 32768
NATURAL_SHARD = 6


def identity():
    build = read(OUT / "build.json")
    checked(build["binary"])
    for key in ("greedy", "combat", "card_rewards", "outside", "outside_metadata"):
        checked(PINS[key])
    old = read(LEARN / "protocol.json")["old_C"]
    checked(old)
    paths = {p.name: sha(p) for p in (HERE / "selection.py", HERE / "branch_collector.py",
                                    HERE / "source_pool.py", HERE / "prod_paths.py")}
    temporal = REPO / "engine/TemporalValue/temporal_features.py"
    return dict(
        base=BASE, continuation=POLICY, budget=96, compact=build,
        frozen={k: PINS[k] for k in ("greedy", "combat", "card_rewards", "outside", "outside_metadata")},
        old_C=old, source_contract=sha(OUT / "source-contract.json"),
        catalog=sha(OUT / "legacy-catalog.json.gz"),
        schema=dict(raw="native public boundary_board / PlayerTurnStart", temporal="sts2.rep12.temporal-c.v1",
                    encoder=sha(temporal)),
        selection=dict(rule=VERSION, cap=MAX_PER_FIGHT, low_bucket=LOW_BUCKET,
                       near_report_hp=NEAR_HP, exact="native CombatState then full public C and physical tape",
                       roots="chronological, one group per deployed natural C", terminals=False),
        sampling=dict(pilot_quota_per_room=PILOT, quota_per_room=TARGET, fresh_range=list(FRESH),
                      legacy_split="train", new_holdout="SHA256 world mod 20 = 0", worlds_never_cross=True),
        label="native actual H(C)-H_T; no synthetic target; start-C recorded once; shared original physical Driver",
        implementation=paths)


def write_shard(stage, block, stamp, naturals, groups, branches, times, origin):
    base = RAW / "shards" / stage
    names = {}
    for tag, rows in (("natural", naturals), ("pairs", groups), ("branches", branches)):
        path = base / tag / f"{block:05}.json.gz"
        stat = write(path, dict(identity=stamp, origin=origin, rows=rows), sync=True)
        names[tag] = dict(path=path.relative_to(ASSET).as_posix(), **stat)
    stats = dict(natural=len(naturals), verified=sum("proof" in n for n in naturals),
                 natural_C=sum(n.get("C_count", 0) for n in naturals), complete=len(groups),
                 branch=len(branches), later_C=sum(len(b["later_C"]) for b in branches))
    summaries = []
    for g in groups:
        ids = [c["record"] for c in g["choices"]]
        assert len(ids) == len(set(ids)) == 4
        summaries.append(dict(id=g["id"], room=g["room"], seed=g["seed"], split=g["split"]))
    receipt = dict(identity=stamp, origin=origin, block=block, stats=stats, proofs=names, groups=summaries,
                   natural_keys=[[e["seed"], e["offset"], e["room"]] for e in naturals], times=dict(times))
    path = base / "commits" / f"{block:05}.json"
    write(path, receipt, sync=True)
    return path


def work(binary, tasks, results, stamp, lanes):
    from branch_collector import Collector

    def thread():
        collector = Collector(binary)
        try:
            while True:
                task = tasks.get()
                if task is None:
                    return
                stage, block, entries, origin = task
                start = time.perf_counter_ns()
                collector.clock = Counter()
                try:
                    natural, pairs, branches, audits = [], [], [], []
                    for spec in entries:
                        n, gs, bs, checks = collector.explore(spec)
                        natural.append(n)
                        pairs.extend(gs)
                        branches.extend(bs)
                        audits.extend(checks)
                    collector.verify(audits)
                    assert all("proof" in b for b in branches)
                    acted = time.perf_counter_ns()
                    collector.clock["before_write_ns"] = acted-start
                    path = write_shard(stage, block, stamp, natural, pairs, branches, collector.clock, origin)
                    results.put(("ok", stage, block, str(path), time.perf_counter_ns()-acted))
                except Exception:
                    results.put(("error", stage, block, traceback.format_exc(), 0))
                    return
        finally:
            collector.close()

    with ThreadPoolExecutor(lanes) as pool:
        for f in [pool.submit(thread) for _ in range(lanes)]:
            f.result()


class ProductionPool:
    def __init__(self, binary, stamp, processes, lanes):
        context = mp.get_context("spawn")
        self.jobs, self.results = context.Queue(), context.Queue()
        self.workers = [context.Process(target=work, args=(binary, self.jobs, self.results, stamp, lanes))
                        for _ in range(processes)]
        self.lanes = lanes
        self.stamp = stamp
        for w in self.workers:
            w.start()

    def close(self, graceful=True):
        if graceful:
            for _ in range(len(self.workers)*self.lanes):
                self.jobs.put(None)
        else:
            self.jobs.cancel_join_thread()
        for w in self.workers:
            if not graceful and w.is_alive():
                w.terminate()
            w.join(8)
            if w.is_alive():
                w.terminate()
                w.join()
        self.jobs.close()
        self.results.close()

    def wave(self, stage, blocks, origin):
        seen = {}
        waiting = set()
        t = time.perf_counter()
        write_ns = 0
        for index, batch in blocks:
            path = RAW / "shards" / stage / "commits" / f"{index:05}.json"
            if path.exists():
                payload = read(path)
                assert payload["identity"] == self.stamp and payload["origin"] == origin
                assert payload["natural_keys"] == [[e["seed"], e["offset"], e["room"]] for e in batch]
                for a in payload["proofs"].values():
                    checked(a)
                seen[index] = path
            else:
                self.jobs.put((stage, index, batch, origin))
                waiting.add(index)
        while waiting:
            try:
                status, where, block, message, elapsed = self.results.get(timeout=4)
            except Empty:
                if any(w.exitcode is not None for w in self.workers):
                    raise RuntimeError(f"Worker stopped: {[w.exitcode for w in self.workers]}")
                continue
            if status == "error":
                raise RuntimeError(f"Shard {where}/{block}: {message}")
            assert stage == where and block in waiting
            seen[block] = Path(message)
            waiting.remove(block)
            write_ns += elapsed
        return [seen[k] for k in sorted(seen)], time.perf_counter()-t, write_ns


def legacy():
    data = read(OUT / "legacy-catalog.json.gz")
    return [dict(item, source_ref=data["sources"][item["source"]],
                 legacy_ref=data["natural"][item["natural_shard"]]) for item in data["entries"]]


def order_pilot(all_entries, limit=None):
    def rank(e):
        return (sha256(f"REP12-TEMP-2A/pilot/{e['seed']}".encode()).digest(), e["offset"])
    per_room = [iter(sorted((r for r in all_entries if r["room"] == room), key=rank)) for room in ROOMS]
    # Interlace the preordered strata. Membership uses only world and physical entry identity.
    zipped = (e for pair in zip(*per_room, strict=True) for e in pair)
    if limit is None:
        return list(zipped)
    from itertools import islice
    return list(islice(zipped, limit))


def blocks(rows, size=NATURAL_SHARD):
    return [(i//size, rows[i:i+size]) for i in range(0, len(rows), size)]


class Progress:
    def __init__(self, stage, stamp, quota):
        self.path = OUT / f"{stage}-progress.json"
        self.stage = stage
        self.quota = quota
        self.data = dict(identity=stamp, waves=[], sources=[], accepted=dict.fromkeys(ROOMS, 0))
        if self.path.exists():
            restored = read(self.path)
            assert stamp == restored["identity"]
            self.data = restored
        self.completed = {a["path"] for w in self.data["waves"] for a in w["receipts"]}

    def add(self, refs, elapsed, write_ns, stage):
        selected = self.data["accepted"]
        wave = dict(stage=stage, receipts=[], elapsed=elapsed, write_ns=write_ns)
        attempts = Counter()
        for f in refs:
            ref = pin(f)
            if ref["path"] in self.completed:
                continue
            data = read(f)
            indices = []
            for i, g in enumerate(data["groups"]):
                if selected[g["room"]] < self.quota:
                    selected[g["room"]] += 1
                    indices.append(i)
            attempts.update(data["stats"])
            self.completed.add(ref["path"])
            wave["receipts"].append(dict(ref, admit=indices))
        if wave["receipts"]:
            wave["stats"] = dict(attempts)
            self.data["waves"].append(wave)
            self.flush()
            print(self.stage, stage, selected, "new", dict(attempts),
                  f"wave {elapsed:.2f}s", flush=True)

    def flush(self):
        write(self.path, self.data, sync=True)

    def complete(self):
        return all(self.data["accepted"][room] >= self.quota for room in ROOMS)


def have_time():
    return time.time() + 40 < cutoff()


def stage(mode, processes, lanes, smoke, source_workers):
    RAW.mkdir(parents=True, exist_ok=True)
    spec = identity()
    stamp = seal(OUT / (f"smoke-identity-{VERSION}.json" if smoke else "production-identity.json"), spec)
    binary = checked(spec["compact"]["binary"])
    all_entries = legacy()
    if mode == "formal":
        pilot = Progress("pilot", stamp, PILOT)
        assert pilot.complete()
        formal = Progress("formal", stamp, TARGET)
        measurements = OUT / "pilot-metrics.json"
        pilot_metrics = read(measurements)
        assert all(pilot_metrics["accepted"][r] == PILOT for r in ROOMS)
        assert not any(pilot_metrics["cohorts"][r]["unverified"] for r in ROOMS)
        contract = dict(identity=stamp, pilot=sha(pilot.path), pilot_metrics=sha(measurements),
                        runtime=dict(processes=processes, lanes=lanes, source_workers=source_workers,
                                     shard=NATURAL_SHARD, source_wave=WAVE),
                        rule="prioritize 12J training entrances, then new seed waves; skip saturated room while retaining its natural assets",
                        budget=sha(OUT / "budget.json"), scheduler=sha(HERE / "produce.py"),
                        cap=TARGET, pilot_eligible="same immutable production identity")
        seal(OUT / "formal-contract.json", contract)
        for w in pilot.data["waves"]:
            formal.add([ASSET / d["path"] for d in w["receipts"]], 0, 0, "pilot-import")
        old_done = {(world, step) for w in pilot.data["waves"] for a in w["receipts"]
                    for world, step, _ in read(ASSET / a["path"])["natural_keys"]}
        schedule = [e for e in all_entries if (e["seed"], e["offset"]) not in old_done]
    else:
        schedule = order_pilot(all_entries, smoke if smoke else None)
    pool = ProductionPool(binary, stamp, processes, lanes)
    failed = True
    try:
        slots = max(1, processes*lanes)
        if mode != "formal":
            # Small waves retain tight pilot accounting. Any completed surplus remains in the shards.
            return_phase = "smoke" if smoke else "pilot"
            progress = Progress(return_phase, stamp, 2**31-1 if smoke else PILOT)
            batches = blocks(schedule, 1 if smoke else 3)
            for i in range(0, len(batches), slots if smoke else 10):
                if not have_time() or progress.complete():
                    break
                chosen = batches[i:i+(slots if smoke else 10)]
                if all((RAW / "shards" / return_phase / "commits" / f"{j:05}.json").exists() for j, _ in chosen):
                    if all((RAW / "shards" / return_phase / "commits" / f"{j:05}.json").relative_to(ASSET).as_posix()
                           in progress.completed for j, _ in chosen):
                        continue
                paths, seconds, writing = pool.wave(return_phase, chosen, "12J")
                progress.add(paths, seconds, writing, return_phase)
            if not smoke and have_time() and not progress.complete():
                raise RuntimeError("Pilot failed to obtain 192 complete groups in each room")
            failed = False
            return
        natural = []
        for which, room in enumerate(ROOMS):
            parts = blocks([r for r in schedule if r["room"] == room])
            natural.extend((i * len(ROOMS) + which, batch) for i, batch in parts)
        natural.sort()
        for i in range(0, len(natural), slots*2):
            if not have_time() or formal.complete():
                break
            wave = []
            for j, batch in natural[i:i+slots*2]:
                commit = RAW / "shards" / "legacy" / "commits" / f"{j:05}.json"
                if commit.relative_to(ASSET).as_posix() in formal.completed:
                    continue
                if commit.exists() or formal.data["accepted"][batch[0]["room"]] < TARGET:
                    wave.append((j, batch))
            if wave:
                refs, seconds, writing = pool.wave("legacy", wave, "12J")
                formal.add(refs, seconds, writing, "legacy")
        supply = SourceSupply(source_workers) if have_time() and not formal.complete() else None
        for start in range(FRESH[0], sum(FRESH)-WAVE+1, WAVE):
            if supply is None or formal.complete() or not have_time():
                break
            if any(info["start"] == start and info["finished"] for info in formal.data["sources"]):
                continue
            result = supply.wave(start)
            if result is None:
                break
            entries, receipt = result
            prior = next((info for info in formal.data["sources"] if info["start"] == start), None)
            if prior:
                assert prior["sources"] == receipt["sources"]
                receipt = prior
            else:
                receipt["room_filter"] = [r for r in ROOMS if formal.data["accepted"][r] < TARGET]
                receipt["finished"] = False
                formal.data["sources"].append(receipt)
                formal.flush()
            scheduled = [e for e in entries if e["room"] in receipt["room_filter"]]
            fresh_stage = f"fresh-{start}"
            fresh_blocks = blocks(scheduled)
            for i in range(0, len(fresh_blocks), slots*2):
                if not have_time():
                    break
                refs, seconds, writing = pool.wave(fresh_stage, fresh_blocks[i:i+slots*2], f"new:{start}")
                formal.add(refs, seconds, writing, fresh_stage)
            receipt["finished"] = all((RAW / "shards" / fresh_stage / "commits" / f"{j:05}.json").relative_to(ASSET).as_posix()
                                       in formal.completed for j, _ in fresh_blocks)
            formal.flush()
            if not receipt["finished"]:
                break
        failed = False
    finally:
        pool.close(graceful=not failed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("pilot","formal"))
    parser.add_argument("--processes", type=int, default=8)
    parser.add_argument("--lanes", type=int, default=2)
    parser.add_argument("--source-workers", type=int, default=12)
    parser.add_argument("--smoke", type=int, default=0)
    args = parser.parse_args()
    assert (not args.smoke or args.mode == "pilot") and args.processes > 0 and args.lanes > 0
    stage(args.mode,args.processes,args.lanes,args.smoke,args.source_workers)


