"""Freeze new natural Boss roots and preserve the unfiltered world ledger."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import json
from time import perf_counter

from ceiling02_paths import CEILING03, OUT, P5C, PREVIOUS, RAW, artifact, checked, digest, pin, read, save
from ceiling02_produce import battle_entry, initialize, play

BOSSES = (
    "CEREMONIAL_BEAST_BOSS", "LAGAVULIN_MATRIARCH_BOSS", "SOUL_FYSH_BOSS",
    "THE_KIN_BOSS", "VANTOM_BOSS", "WATERFALL_GIANT_BOSS",
)
SOURCE_START = 4197161000
SOURCE_COUNT = 432
TARGET_PER_BOSS = 16


def source_plan():
    path = OUT / "source-plan.json"
    sources = sorted(range(SOURCE_START, SOURCE_START + SOURCE_COUNT),
                     key=lambda source: digest(["rep16-ceiling1-source-order", source]))
    prior = read(PREVIOUS / "world-plan.json")["sources"] + read(CEILING03 / "fresh-plan.json")["sources"]
    assert not set(sources).intersection(prior)
    plan = {
        "sources": sources,
        "seed_format": "C2A{source}",
        "environment": "v0.114.0 Ironclad A10 NoSL Act 1",
        "basis": "Frozen v0.114.0 JB-114, source order frozen independently of combat outcomes",
        "choice": "All natural Boss arrivals in source hash order; first 16 per encounter; remaining in separate reserve order",
        "bosses": BOSSES,
        "target_per_boss": TARGET_PER_BOSS,
        "cohort": "every four positions per Boss in frozen order; six-way common ranked batches",
        "admission": "Boss encounter and physical entrance only; attempt failures never replaced after freeze",
        "previous_namespaces": {"ceiling02": prior[:24], "ceiling03": prior[24:]},
    }
    if not path.is_file():
        save(path, {**plan, "frozen_at": datetime.now().astimezone().isoformat()})
    frozen = read(path)
    assert frozen["sources"] == sources and frozen["bosses"] == list(BOSSES)
    return frozen


def policy():
    identity = read(P5C / "policy-lock.json")
    inputs = {
        "collector": artifact("build-collector-plating.json")["binary"],
        "outside": identity["outside"],
        "teachers": {"J-B": identity["teachers"]["J-B"]},
    }
    for ref in (inputs["collector"], inputs["teachers"]["J-B"]["weight"],
                *(inputs["outside"][key] for key in ("combat", "outside", "card_rewards"))):
        checked(ref)
    return inputs


def produce():
    plan = source_plan()
    cfg = policy()
    raw = RAW / "source-tapes"
    raw.mkdir(parents=True, exist_ok=True)
    production = OUT / "production.json"
    if production.is_file():
        raise FileExistsError("The original production ledger is already frozen")
    start = perf_counter()
    indices_by_seed = {seed: index for index, seed in enumerate(plan["sources"])}
    jobs = [seed for seed, index in indices_by_seed.items() if not (raw / f"{index:03}.private.json.gz").is_file()]
    if jobs:
        with ProcessPoolExecutor(8, initializer=initialize, initargs=(cfg,)) as pool:
            for row in pool.map(play, jobs, chunksize=1):
                index = indices_by_seed[row["seed"]]
                save(raw / f"{index:03}.private.json.gz", row)
                if (index + 1) % 24 == 0:
                    print("source production", index + 1, "/", SOURCE_COUNT, flush=True)
    arrivals = defaultdict(list)
    worlds = []
    status = Counter()
    for index, seed in enumerate(plan["sources"]):
        path = raw / f"{index:03}.private.json.gz"
        row = read(path)
        assert row["seed"] == seed
        status[row["status"]] += 1
        world = row.get("world", {})
        bosses = [room for room in world.get("act1_rooms", ()) if room["room"] == "Boss"]
        assert len(bosses) <= 1
        record = {"source": seed, "order": index, "status": row["status"], "wall_s": row["wall"],
                  "clock_s": row.get("clock"), "native_search": row.get("native"), "tape": pin(path),
                  "boss": bosses[0]["enc"] if bosses else None}
        if bosses:
            room, = bosses
            battle = next((b for b in world["settled"] if b["entry_step"] == room["step"]), None)
            entry = battle_entry(row, index, room, battle)
            arrivals[entry["encounter"]].append(entry)
            record["entrance_id"] = entry["id"]
        worlds.append(record)
    if set(arrivals) - set(BOSSES):
        raise ValueError(f"Unexpected natural Boss: {set(arrivals) - set(BOSSES)}")
    if not all(len(arrivals[boss]) >= TARGET_PER_BOSS for boss in BOSSES):
        print("source bank has a quota shortfall", {boss: len(arrivals[boss]) for boss in BOSSES}, flush=True)
    max_rank = min(TARGET_PER_BOSS, *(len(arrivals[boss]) for boss in BOSSES))
    formal = [dict(arrivals[boss][rank], rank=rank, cohort=rank // 4)
              for rank in range(max_rank) for boss in BOSSES]
    reserve = [dict(entry, rank=rank) for boss in BOSSES
               for rank, entry in enumerate(arrivals[boss]) if rank >= max_rank]
    entries = raw / "formal-entrances.private.json.gz"
    alternate = raw / "reserve-entrances.private.json.gz"
    save(entries, formal)
    save(alternate, reserve)
    def public_index(entry):
        return {key: entry[key] for key in ("id", "seed", "source", "entry", "encounter", "rank")}
    save(OUT / "panel.json", {"frozen_at": datetime.now().astimezone().isoformat(),
                             "source_plan_sha256": digest(plan), "collector": cfg["collector"],
                             "entries": pin(entries), "reserve_entries": pin(alternate),
                             "formal": [dict(public_index(entry), cohort=entry["cohort"]) for entry in formal],
                             "reserve": [public_index(entry) for entry in reserve]})
    save(production, {"source_worlds": worlds, "statuses": status, "policy": cfg,
                      "boss_arrivals": {boss: len(arrivals[boss]) for boss in BOSSES},
                      "nonarrival": sum(not row["boss"] for row in worlds),
                      "completed_formal_ranks": max_rank, "wall_s": perf_counter() - start})
    print("frozen:", len(formal), "entrances;", len(reserve), "reserve", flush=True)


def profile():
    panel = read(OUT / "panel.json")
    production = read(OUT / "production.json")
    cfg = policy()
    assert cfg["collector"] == panel["collector"]
    worlds = {row["source"]: row for row in production["source_worlds"]}
    start = perf_counter()
    rows = []
    with ProcessPoolExecutor(8, initializer=initialize, initargs=(cfg,)) as pool:
        for current in pool.map(play, [entry["seed"] for entry in panel["formal"]], chunksize=1):
            old = read(checked(worlds[current["seed"]]["tape"])[0])
            if old["world"] != json.loads(json.dumps(current["world"])) or old["status"] != current["status"]:
                raise RuntimeError(f"Frozen JB reprofile differs: {current['seed']}")
            rows.append({k: current[k] for k in ("seed", "status", "wall", "clock", "native")})
    save(OUT / "jb-profile.json", {"workers": 8, "identical_act1": len(rows), "wall_s": perf_counter() - start,
                                  "rows": rows})


if __name__ == "__main__":
    import sys

    {"produce": produce, "profile": profile}[sys.argv[1]]()
