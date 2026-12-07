"""Freeze paired source allocation and run the unfiltered JB-114 production arm."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from hashlib import sha256
from time import perf_counter
import sys

from ceiling02_paths import CEILING0, CLOCK, OUT, RAW, REPO, artifact, digest, pin, read, save
from ceiling02_produce import initialize, play
from ceiling1_panel import BOSSES, policy
from ceiling2_source import source_plan


def lock_scale():
    path = OUT / "scale.json"
    if path.is_file():
        return read(path)
    pilot = read(OUT / "sn-pilot.json")
    assert pilot["assigned"] == len(source_plan()["pilot"])
    if sum(row["cold_verified"] and row["end"]["status"] == "boss_entrance" for row in pilot["results"]) < 4:
        raise RuntimeError("Fewer than four independently verified pilot entrances")
    start = datetime.now().astimezone()
    end = datetime.fromisoformat(CLOCK["run"])
    remaining = (end - start).total_seconds()
    # Allocate at most 54% of the remaining research window to SN production.
    # Preserve the rest for cross-replays, the other arm, and contingencies.
    seconds_per_source = pilot["wall_s"] / pilot["assigned"]
    count = min(192, 12 * int((0.54 * remaining) / (12 * seconds_per_source * 1.08)))
    if count < 24:
        raise RuntimeError("Insufficient fixed common-source capacity at measured throughput")
    selected = source_plan()["sources"][:count]
    sizes = {"frozen_at": start.isoformat(), "source_order_sha256": digest(source_plan()), "sources": selected,
             "workers": 6, "seconds_per_sn_source_pilot": seconds_per_source,
             "remaining_wall_s_at_lock": remaining, "planned_sources": count,
             "formula": "min(192, floor_12(0.54 * remaining_before_worker_cutoff / (1.08 * pilot_seconds_per_source)))",
             "first_formal_target_per_boss": 16, "report_minimum_per_boss": 8,
             "pairing_stop": "reserve remaining time for agreed paired attempts and verification; do not consult outcome for sampling"}
    save(path, sizes)
    print("formal source allocation", count, "SN estimated seconds/source", seconds_per_source, flush=True)
    return sizes


def produce_jb(which):
    seeds = source_plan()["pilot"] if which == "pilot" else lock_scale()["sources"]
    cfg = policy()
    folder = RAW / "jb-sources" / which
    folder.mkdir(parents=True, exist_ok=True)
    start = perf_counter()
    waiting = [seed for seed in seeds if not (folder / f"{seed}.private.json.gz").is_file()]
    if waiting:
        workers = 4 if which == "formal" else 6
        with ProcessPoolExecutor(workers, initializer=initialize, initargs=(cfg,)) as pool:
            for row in pool.map(play, waiting, chunksize=1):
                save(folder / f"{row['seed']}.private.json.gz", row)
    results = []
    for seed in seeds:
        path = folder / f"{seed}.private.json.gz"
        item = read(path)
        assert item["seed"] == seed
        world = item.get("world", {})
        bosses = [r for r in world.get("act1_rooms", ()) if r["room"] == "Boss"]
        assert len(bosses) <= 1
        if bosses:
            boss, = bosses
            assert boss["enc"] in BOSSES
            end = {"status": "boss_entrance", "encounter": boss["enc"], "floor": boss["floor"]}
        else:
            end = {"status": "death" if item["status"] == "Death" else item["status"]}
        results.append({"seed": seed, "end": end, "act1_status": item["status"], "cost_s": item["wall"],
                        "native_clock": item.get("clock"), "tape": pin(path), "cold_verified": False})
    save(OUT / f"jb-{which}.json", {"assigned": len(seeds), "policy": cfg, "wall_s": perf_counter() - start,
                                   "statuses": Counter(q["end"]["status"] for q in results), "results": results})
    print("jb", which, Counter(q["end"]["status"] for q in results), flush=True)


def freeze_panel(which):
    filename = "panel.json" if which == "formal" else "pilot-panel.json"
    destination = OUT / filename
    if destination.exists():
        raise FileExistsError(destination)
    sources = {o: read(OUT / f"{o.lower()}-{which}.json") for o in ("JB", "SN")}
    keys = [[row["seed"] for row in data["results"]] for data in sources.values()]
    expected = lock_scale()["sources"] if which == "formal" else source_plan()["pilot"]
    assert all(key == expected[:len(key)] for key in keys)
    assigned = set(expected)
    by_group = {(origin,boss):[] for origin in ("JB","SN") for boss in BOSSES}
    for origin, book in sources.items():
        for index, row in enumerate(book["results"]):
            assert row["seed"] in assigned
            if row["end"]["status"] == "boss_entrance":
                by_group[origin,row["end"]["encounter"]].append(
                    {"seed": row["seed"], "source_index": index, "origin": origin, "encounter": row["end"]["encounter"]})
    cap = 16 if which == "formal" else len(expected)
    panel, backup = [], []
    for rank in range(max(len(rows) for rows in by_group.values())):
        for group, rows in by_group.items():
            if rank < len(rows):
                (panel if rank < cap else backup).append(dict(rows[rank], rank=rank, cohort=rank//2))
    report = {"frozen_at": datetime.now().astimezone().isoformat(), "common_assigned": expected,
              "production": {origin:digest(book) for origin,book in sources.items()}, "formal": panel, "reserve": backup,
              "selection": "origin and natural encounter, earliest assigned common source indices; never conditioned on alignment or results",
              "by_origin_encounter": {origin: {boss:len(by_group[origin,boss]) for boss in BOSSES} for origin in ("JB","SN")}}
    save(destination, report)
    print("frozen", which, Counter(r["origin"] for r in panel), flush=True)


def pairing_lock():
    panel = read(OUT/"panel.json")
    receipts = [read(p) for p in sorted(OUT.glob("pair-pilot-*.json"))]
    if not receipts or sum(r["paired"] and r["origin"]=="SN" for data in receipts for r in data["results"]) < 2:
        raise RuntimeError("Pilot has fewer than two certified SN-source pairings")
    filename = OUT/"pairing-lock.json"
    if filename.exists():
        raise FileExistsError(filename)
    pilot_count = sum(p["assigned"] for p in receipts)
    seconds_per_attempt = receipts[-1]["completed_s"] / pilot_count
    restoration = read(OUT/"control-task-c.json")["results"]
    tracker = read(OUT/"control-boss-tracker.json")["results"]
    assert len(restoration)==len(tracker)==6
    assert all(r["settlement_and_actions_equal"] and r["first_candidate_set_equal"] for r in restoration)
    assert all(r["same_scores"] for r in tracker)
    code = ("ceiling02_paths.py","ceiling02_pair.py","ceiling02_binding.py","ceiling03_prefix.py","ceiling03_rewards.py",
            "ceiling2_inverse.py","ceiling2_pair.py","ceiling2_source.py","ceiling2_solo.py")
    save(filename, {"panel_sha256":digest(panel),"frozen_at":datetime.now().astimezone().isoformat(),
          "pilot_records":pilot_count,"seconds_per_attempt_pilot":seconds_per_attempt,
          "rule":"start each complete frozen rank cohort only if 1.15 x pilot cost plus 120 seconds fit",
          "native_policy":policy(),"official":artifact("build-official.json"),
          "auditor":artifact("build-auditor-plating.json")["binary"],"ema":read(CEILING0/"weights-v2.2.json"),
          "verification_code_sha256":{name:sha256((REPO/"engine/ExplorationLoop"/name).read_bytes()).hexdigest() for name in code},
          "selection": "source outcomes are never inputs for pairing"})


if __name__ == "__main__":
    command, *argv = sys.argv[1:]
    {"scale": lock_scale, "jb": produce_jb, "panel": freeze_panel, "pairing-lock":pairing_lock}[command](*argv)
