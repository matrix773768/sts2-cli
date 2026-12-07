"""Cross-run the two frozen Boss policies at independently restored physical roots."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
from time import perf_counter, time_ns
import sys

from ceiling01_capture import dependencies
from ceiling02_paths import CLOCK, OUT, RAW, REPO, artifact, checked, digest, pin, read, save
from ceiling02_pair import verify_entry
from ceiling02_produce import battle_entry, initialize
import ceiling02_produce
from ceiling1_panel import BOSSES, policy
from ceiling2_inverse import restore


def natural_jb_entry(row, rank):
    full = read(checked(row["tape"])[0])
    world = full["world"]
    room, = [r for r in world["act1_rooms"] if r["room"] == "Boss"]
    bout = next((r for r in world["settled"] if r["entry_step"] == room["step"]), None)
    # JSON dictionary keys are strings in the source replay ledger.
    world["branch_samples"] = {int(k): v for k, v in world["branch_samples"].items()}
    world["terminal_samples"] = {int(k): v for k, v in world["terminal_samples"].items()}
    result = battle_entry(full, rank, room, bout)
    result["origin"] = "JB"
    return result


def collect_boss(work):
    """Execute the unmodified collector's natural-prefix task C with actual O96."""
    p, lane, worker = ceiling02_produce.LOCAL
    from collections import Counter
    entry = work["entry"]
    root = work["root"]
    t = perf_counter()
    lane.clock = Counter()
    try:
        job = dict(p.full(entry["seed"], infer=True, extended=True, task="C", prefix=entry["original_tape"],
                         floor=root["run"]["floor"], room="Boss", act=root["run"]["act"], boss=1,
                         enc=entry["encounter"], pct=0, measure_prefix=True),
                   open=True, search=True, transition_limit=96, room_dispatch=True)
        ledger, _, _ = worker.run(job, lane.score, lane.outer, lane.clock)
        queries = ledger["search_log"]
        assert all(row["stats"]["steps"] <= 96 and not row["stats"].get("invalid") for row in queries)
        bouts = ledger["settled"]
        if len(bouts) != 1 or ledger["status"] not in {"BattleVictory", "Boss1Clear", "Death"}:
            return {"status": "jb_boss_search_unsettled", "episode": ledger, "wall_s": perf_counter()-t}
        bout, = bouts
        selected = dict(entry, jb_tape=[x[1] for x in bout["actions"]],
                        original_result={"entry_hp": bout["entry"], "hp": bout["hp"], "win": bout["win"], "potions": bout["potions"]})
        return {"status": "jb_boss_search_settled", "entry": selected, "episode": ledger,
                "wall_s": perf_counter()-t, "clock": dict(lane.clock), "search_prep_ns": sum(q["generation_ns"] for q in queries)}
    except Exception as exc:
        return {"status": "jb_boss_search_exception", "error": type(exc).__name__, "detail": str(exc)[:1600],
                "wall_s": perf_counter()-t}


def sn_origin_entry(row, inverse, at, inspection):
    full = read(checked(inverse["tape"])[0])
    root = read(next(p for p in inspection.glob("rust-boss-root.private.json.gz")))
    assert row["seed"] == full["seed"]
    return {"entry": {"id": digest(["rep16-ceiling2-SN", row["seed"], row["end"]["encounter"]]), "source": at,
                      "seed": row["seed"], "encounter": row["end"]["encounter"], "category": "Boss", "origin": "SN",
                      "original_tape": full["prefix"], "inverse_tape": inverse["tape"],
                      "sn_source_tape": row["tape"], "expected_physical_root": full["root"]}, "root": root}


def inherit_inverse(result, dest):
    return {**result, "tape": pin(dest/"inverse.private.json.gz"),
            "assets": [pin(p) for p in dest.iterdir() if p.is_file()]}


def sn_independently_settled(proof):
    if not proof:
        return False
    attempts = proof["attempts"]
    sn, cold = attempts.get("sn", {}), attempts.get("sn_cold", {})
    return (sn.get("status") in {"native_win", "native_death"} and cold.get("status") == sn["status"]
            and cold.get("root") == sn.get("root") and cold.get("terminal") == sn.get("terminal"))


def paired(which):
    dependencies()
    panel = read(OUT / ("panel.json" if which == "formal" else "pilot-panel.json"))
    src = {origin: {r["seed"]:r for r in read(OUT / f"{origin.lower()}-{which}.json")["results"]}
           for origin in ("JB", "SN")}
    runner = RAW / "p" / (which[0] + format(time_ns(), "x")[-10:])
    runner.mkdir(parents=True)
    start = perf_counter()
    admission = read(OUT / "pairing-lock.json") if which == "formal" else None
    if admission:
        assert admission["panel_sha256"] == digest(panel)
        assert admission["native_policy"] == policy() and admission["official"] == artifact("build-official.json")
        checked(admission["auditor"])
        checked(admission["ema"])
        for name,checksum in admission["verification_code_sha256"].items():
            assert sha256((REPO/"engine/ExplorationLoop"/name).read_bytes()).hexdigest() == checksum

    def inspect(spec):
        origin, seed = spec["origin"], spec["seed"]
        row = src[origin][seed]
        outer = runner / origin / str(seed)
        outer.mkdir(parents=True)
        item = dict(spec)
        if origin == "JB":
            item["entry"] = natural_jb_entry(row, spec["rank"])
        elif not row["cold_verified"]:
            item["failure"] = "uncertified_sn_source"
        else:
            dest = outer / "inverse"
            inspection = restore(row, dest)
            item["inverse"] = inherit_inverse({k:v for k,v in inspection.items() if k not in ("bindings","prefix")}, dest)
            if inspection["status"] == "strict_boss_root":
                item["work"] = sn_origin_entry(row, item["inverse"], spec["rank"], dest)
            else:
                item["failure"] = inspection["status"]
        save(outer / "preparation.json", item)
        return item

    def run_pair(item):
        seed, origin = item["seed"], item["origin"]
        outer = runner / origin / str(seed)
        if "failure" in item:
            proof = None
        else:
            proof = verify_entry(item["entry"], outer, directory_key="v")
        final = {**{k:v for k,v in item.items() if k not in ("entry","work")},
                 "paired": proof is not None and proof["independent_paired"], "result": proof}
        if which == "formal" and origin == "SN" and not sn_independently_settled(proof):
            from ceiling2_solo import verified_solo
            final["sn_solo"] = verified_solo(src[origin][seed], outer/"sn-solo")
        save(outer / "result.json", final)
        print(which, origin, seed, item["encounter"], final["paired"], final.get("failure"), flush=True)
        return final

    all_rows = []
    cohorts = sorted({row["cohort"] for row in panel["formal"]})
    for cohort in cohorts:
        specs = [row for row in panel["formal"] if row["cohort"] == cohort]
        if admission:
            end = datetime.fromisoformat(CLOCK["run"])
            remaining = (end - datetime.now().astimezone()).total_seconds()
            needed = len(specs) * admission["seconds_per_attempt_pilot"] * 1.15 + 120
            if remaining < needed:
                save(OUT/"pairing-stop.json", {"stopped_before_cohort":cohort,"remaining_s":remaining,"cost_s":needed})
                break
        save(OUT/f"started-{which}-{cohort:02}.json",
             {"directory":runner.relative_to(RAW).as_posix(),"specs":specs,"start":datetime.now().astimezone().isoformat()})
        cohort_start = perf_counter()
        with ThreadPoolExecutor(8) as pool:
            staged = list(pool.map(inspect, specs))
        starts = [(i, item["work"]) for i,item in enumerate(staged) if "work" in item]
        if starts:
            with ProcessPoolExecutor(4, initializer=initialize, initargs=(policy(),)) as pool:
                for (i, _), answer in zip(starts, pool.map(collect_boss, [job for _,job in starts]), strict=True):
                    item = staged[i]
                    outer = runner / item["origin"] / str(item["seed"])
                    pay = outer / "jb-takeover.private.json.gz"
                    save(pay, answer)
                    item["jb_takeover"] = pin(pay)
                    if answer["status"] == "jb_boss_search_settled":
                        item["entry"] = answer["entry"]
                    else:
                        item["failure"] = answer["status"]
        with ThreadPoolExecutor(6) as pool:
            finished = list(pool.map(run_pair, staged))
        save(OUT / f"pair-{which}-{cohort:02}.json", {"results": finished, "assigned": len(finished),
             "completed_s": perf_counter()-start, "cohort_wall_s": perf_counter()-cohort_start, "cohort": cohort})
        all_rows.extend(finished)
    print(which, len(all_rows), Counter(r["origin"] for r in all_rows if r["paired"]), flush=True)


if __name__ == "__main__":
    paired(sys.argv[1])
