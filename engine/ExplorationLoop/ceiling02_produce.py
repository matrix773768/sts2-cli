"""Produce a frozen small set of natural JB-114 physical tapes, without external model inputs."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from time import perf_counter, time_ns
import traceback

from ceiling02_paths import CEILING1, HARD_AUDIT, OUT, P5C, RAW, SEED_PREFIX, checked, digest, pin, read, save

LOCAL = None


def freeze():
    seeds = sorted(range(4160202000, 4160202024), key=lambda seed: digest([SEED_PREFIX, seed]))
    plan = {"seed_namespace": SEED_PREFIX, "sources": seeds, "scope": "v0.114.0 Ironclad A10 NoSL",
            "entry_selection": "first ordinary entry in 12 fixed sources, then earliest distinct reachable Elite/Boss per encounter",
            "entry_cap": 24, "mentor": "frozen JB / U5313 / O96 / frozen 5C outside policies",
            "selection": "physical prefix, room type and encounter only; do not read SpireNet outcomes"}
    path = OUT / "world-plan.json"
    if path.exists():
        assert read(path) == plan
    else:
        save(path, plan)
    return plan


def initialize(binding):
    import pipeline
    global LOCAL
    from pipeline import Native, Lane, p
    log_root = RAW / "production"
    log_root.mkdir(parents=True, exist_ok=True)
    pipeline.RAW = p.native.LOG = p.wire.LOG = log_root
    p.torch.set_num_threads(1)
    lane = Lane("O96", "compact")
    model = checked(binding["teachers"]["J-B"]["weight"])[0]
    lane.sc.model.load_state_dict(p.torch.load(model, map_location="cpu", weights_only=False)["model"])
    worker = Native(checked(binding["collector"])[0], True)
    LOCAL = (p, lane, worker)
    Finalize(None, worker.close, exitpriority=20)


def play(seed):
    p, lane, worker = LOCAL
    t = perf_counter()
    try:
        lane.clock = Counter()
        job = dict(p.full(seed, infer=True, extended=True), open=True, search=True, transition_limit=96,
                   room_dispatch=True)
        world, menus, _ = worker.run(job, lane.score, lane.outer, lane.clock)
        queries = world["search_log"]
        assert all(q["stats"]["steps"] <= 96 for q in queries)
        status = "invalid_native_search" if any(q["stats"].get("invalid") for q in queries) else world["status"]
        if CEILING1:
            boss_rooms = {r["step"] for r in world["act1_rooms"] if r["room"] == "Boss"}
            lane.clock["search_generation_ns"] = sum(q["generation_ns"] for q in queries)
            lane.clock["boss_search_generation_ns"] = sum(q["generation_ns"] for q in queries if q["act1_entry"] in boss_rooms)
        captured = {}
        terminal = {}
        for row in queries:
            entry = row["act1_entry"]
            options = row["options"]
            if entry not in captured and "chosen" in row and len(options) >= 2:
                chosen = row["chosen"]
                alt = next(i for i in range(len(options)) if i != chosen)
                captured[entry] = {"step": row["step"], "transition_count": row["stats"]["steps"],
                                   "actions": [options[i]["actions"] for i in (chosen, alt)],
                                   "ends": [options[i]["end"] for i in (chosen, alt)]}
            if HARD_AUDIT and entry not in terminal:
                complete = next((o for o in options if o["end"].get("terminal") is True), None)
                if complete is not None:
                    terminal[entry] = {"step": row["step"], "transition_count": row["stats"]["steps"],
                                       "actions": [complete["actions"]], "ends": [complete["end"]]}
        world = {k: world[k] for k in ("world", "status", "steps", "tape", "settled", "act1_rooms", "hash")}
        world["branch_samples"] = captured
        if HARD_AUDIT:
            world["terminal_samples"] = terminal
        return {"seed": seed, "world": world, "status": status, "wall": perf_counter() - t,
                "clock": lane.clock, "native": {"transitions": sum(r["stats"]["steps"] for r in queries),
                                               "deployments": sum("chosen" in r for r in queries)}}
    except Exception as exc:
        return {"seed": seed, "status": "engineering_failure", "error": str(exc)[:1600],
                "trace": traceback.format_exc(), "wall": perf_counter() - t}


def battle_entry(row, index, room, battle):
    world = row["world"]
    at = room["step"]
    tape = world["tape"]
    steps = [a[1] for a in battle["actions"]] if battle else []
    assert steps == tape[at:at + len(steps)]
    branch = world["branch_samples"].get(at)
    record = {"id": digest([SEED_PREFIX, row["seed"], at, room["enc"]]), "seed": row["seed"],
            "source": index, "entry": at, "encounter": room["enc"], "category": room["room"],
            "original_tape": tape[:at], "jb_tape": steps, "root_status": row["status"],
            "branch": branch, "branch_prefix": tape[:branch["step"]] if branch else None,
            "original_result": {"entry_hp": battle["entry"], "hp": battle["hp"], "win": battle["win"],
                                "potions": battle["potions"]} if battle else None}
    end = world.get("terminal_samples", {}).get(at)
    if end is not None:
        record.update(terminal_branch=end, terminal_prefix=tape[:end["step"]])
    return record


def entries(plan, rows):
    ordinary = []
    difficult = {}
    for i, row in enumerate(rows):
        if "world" not in row:
            continue
        world = row["world"]
        by_entry = {battle["entry_step"]: battle for battle in world["settled"]}
        for room in world["act1_rooms"]:
            entry = battle_entry(row, i, room, by_entry.get(room["step"]))
            if room["room"] in {"Elite", "Boss"}:
                difficult.setdefault((room["room"], room["enc"]), entry)
            elif not ordinary or ordinary[-1]["source"] != i:
                ordinary.append(entry)
    chosen = ordinary[:12] + sorted(difficult.values(), key=lambda e: (e["category"], e["encounter"]))
    return chosen[:plan["entry_cap"]]


def run():
    t = perf_counter()
    plan = freeze()
    binding = read(P5C / "policy-lock.json")
    binding["collector"] = read(OUT / "build-collector.json")["binary"]
    for name in ("combat", "outside", "card_rewards"):
        checked(binding["outside"][name])
    checked(binding["teachers"]["J-B"]["weight"])
    checked(binding["collector"])
    folder = RAW / "production" / str(time_ns())
    folder.mkdir(parents=True)
    with ProcessPoolExecutor(6, initializer=initialize, initargs=(binding,)) as pool:
        rows = []
        files = []
        for i, row in enumerate(pool.map(play, plan["sources"])):
            p = folder / f"{i:02}.private.json.gz"
            save(p, row)
            rows.append(row)
            files.append(pin(p))
            print(row["seed"], row["status"], len(row.get("world", {}).get("settled", [])), flush=True)
    picked = entries(plan, rows)
    out = folder / "entrances.private.json.gz"
    save(out, picked)
    save(OUT / "production.json", {"sources": len(rows), "statuses": Counter(r["status"] for r in rows),
         "roots": Counter(e["category"] for e in picked), "tapes": files, "selected": pin(out),
         "actor": binding["outside"]["combat"], "value": binding["teachers"]["J-B"]["weight"],
         "outside": {k: binding["outside"][k] for k in ("outside", "card_rewards")},
         "transitions": sum(r.get("native", {}).get("transitions", 0) for r in rows),
         "deployments": sum(r.get("native", {}).get("deployments", 0) for r in rows),
         "wall_s": perf_counter() - t})


if __name__ == "__main__":
    run()
