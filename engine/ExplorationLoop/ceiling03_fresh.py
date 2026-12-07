"""Harvest Boss entrances from the previously frozen, naturally played 0.3 sources."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import partial
from time import perf_counter, time_ns
import sys

from ceiling01_capture import dependencies
from ceiling02_pair import run_tape, summarize, verify_entry
from ceiling02_paths import OUT, P5C, PLATING_RETIMED, RAW, artifact, checked, pin, read, save
from ceiling02_produce import battle_entry, initialize, play


def produce():
    plan = read(OUT / "fresh-plan.json")
    original = artifact("world-plan.json")
    assert not (set(original["sources"]) & set(plan["sources"]))
    cfg = read(P5C / "policy-lock.json")
    cfg["collector"] = artifact("build-collector-plating.json" if PLATING_RETIMED else "build-collector.json")["binary"]
    begun = perf_counter()
    raw = RAW / "fresh" / str(time_ns())
    raw.mkdir(parents=True)
    counts = Counter()
    natural = Counter()
    entries = []
    receipts = []
    with ProcessPoolExecutor(6, initializer=initialize, initargs=(cfg,)) as pool:
        for i, row in enumerate(pool.map(play, plan["sources"])):
            path = raw / f"world-{i:02}.private.json.gz"
            save(path, row)
            receipts.append(pin(path))
            counts[row["status"]] += 1
            if "world" not in row:
                continue
            bouts = {b["entry_step"]: b for b in row["world"]["settled"]}
            for room in row["world"]["act1_rooms"]:
                if room["room"] == "Boss" and natural[room["enc"]] < 3:
                    natural[room["enc"]] += 1
                    entries.append(battle_entry(row, i, room, bouts.get(room["step"])))
    selected = raw / "boss-entries.private.json.gz"
    save(selected, entries)
    save(OUT / "fresh-production.json", {"selected": pin(selected), "tapes": receipts, "produced": counts,
                                         "by_encounter": natural, "elapsed_s": perf_counter() - begun,
                                         "collector": cfg["collector"]})


def evaluate():
    dependencies()
    info = read(OUT / "fresh-production.json")
    expected = artifact("build-collector-plating.json" if PLATING_RETIMED else "build-collector.json")["binary"]
    assert info["collector"] == expected
    entries = read(checked(info["selected"])[0])
    dest = RAW / "fresh-paired" / str(time_ns())
    dest.mkdir(parents=True)
    started = perf_counter()
    with ThreadPoolExecutor(4) as pool:
        records = list(pool.map(partial(verify_entry, batch=dest), entries))
    save(OUT / "pair-fresh.json", {"requested": len(entries), "results": records, "wall_s": perf_counter() - started,
                                  "confirmed": sum(r["independent_paired"] for r in records), "first": info["selected"]})


def terminal():
    dependencies()
    source = read(OUT / "fresh-production.json")["selected"]
    entries = read(checked(source)[0])
    accepted = {q["id"] for q in read(OUT / "pair-fresh.json")["results"] if q["independent_paired"]}
    cases = []
    encounters = set()
    for entry in entries:
        if entry["id"] not in accepted or not entry.get("terminal_branch") or entry["encounter"] in encounters:
            continue
        encounters.add(entry["encounter"])
        cases.append(dict(entry, branch=entry["terminal_branch"], branch_prefix=entry["terminal_prefix"]))
    dest = RAW / "terminal-branches" / str(time_ns())
    dest.mkdir(parents=True)
    plan = dest / "plan.json"
    save(plan, [{"id": e["id"], "encounter": e["encounter"], "plan": e["branch"]} for e in cases])

    def one(entry):
        folder = dest / entry["id"]
        result = run_tape(entry, folder, "branch0")
        return {"id": entry["id"], "encounter": entry["encounter"], "boundary_certified":
                result.get("c_proof", {}).get("status") == "terminal_match", "outcome": summarize(result),
                "assets": [pin(p) for p in folder.iterdir() if p.is_file()]}

    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(one, cases))
    save(OUT / "terminal-branches.json", {"requested": len(rows), "plan": pin(plan), "records": rows,
                                         "certified": sum(row["boundary_certified"] for row in rows)})


def retimed_fixed():
    if not PLATING_RETIMED:
        raise ValueError("This study arm uses the isolated retimed collector and auditor")
    dependencies()
    frozen = read(checked(read(OUT / "pilot-plan.json")["upstream"])[0])
    old = [entry for entry in frozen if entry["category"] == "Boss"]
    seeds = sorted({entry["seed"] for entry in old})
    cfg = read(P5C / "policy-lock.json")
    cfg["collector"] = artifact("build-collector-plating.json")["binary"]
    dest = RAW / "fixed-retimed" / str(time_ns())
    dest.mkdir(parents=True)
    started = perf_counter()
    by_seed = {}
    tapes = []
    with ProcessPoolExecutor(4, initializer=initialize, initargs=(cfg,)) as pool:
        for row in pool.map(play, seeds):
            path = dest / f"world-{row['seed']}.private.json.gz"
            save(path, row)
            tapes.append(pin(path))
            by_seed[row["seed"]] = row
    candidates = []
    rejected = []
    for entry in old:
        row = by_seed[entry["seed"]]
        world = row.get("world", {})
        room = next((q for q in world.get("act1_rooms", []) if q["enc"] == entry["encounter"]), None)
        updated = None
        if room:
            bout = next((q for q in world["settled"] if q["entry_step"] == room["step"]), None)
            updated = battle_entry(row, entry["source"], room, bout)
        if updated is None or updated["original_tape"] != entry["original_tape"]:
            rejected.append({"encounter": entry["encounter"], "id": entry["id"], "status": "retimed_original_prefix_changed"})
        else:
            assert updated["id"] == entry["id"]
            candidates.append(updated)
    with ThreadPoolExecutor(4) as pool:
        verified = list(pool.map(partial(verify_entry, batch=dest), candidates))
    save(OUT / "retimed-fixed.json", {"requested": len(old), "root_prefixes_equal": len(candidates),
                                     "rejected": rejected, "results": verified, "collector": cfg["collector"], "tapes": tapes,
                                     "wall_s": perf_counter() - started, "confirmed": sum(r["independent_paired"] for r in verified)})


if __name__ == "__main__":
    {"produce": produce, "evaluate": evaluate, "terminal": terminal, "retimed-fixed": retimed_fixed}[sys.argv[1]]()
