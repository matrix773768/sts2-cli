"""Revalidate pinned outputs and seal a stopped CEILING-0.2 run."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
from statistics import mean, median
import json

from ceiling02_paths import CEILING0, OUT, RAW, checked, pin, read, save


def references(value):
    if isinstance(value, dict):
        if "path" in value and "sha256" in value and isinstance(value["path"], str):
            yield value
        else:
            for child in value.values():
                yield from references(child)
    elif isinstance(value, list):
        for child in value:
            yield from references(child)


def elapsed(rows):
    if not rows:
        return None
    return {"samples": len(rows), "mean": mean(rows), "median": median(rows), "min": min(rows), "max": max(rows)}


def statistics(pairs):
    modes = {}
    for mode in ("jb", "sn", "sn_cold"):
        xs = [r["attempts"][mode] for r in pairs if r["independent_paired"]]
        ms = [r["terminal"] for r in xs]
        modes[mode] = {"wins": sum(x["win"] for x in ms), "deaths": sum(not x["win"] for x in ms),
                       "hp": elapsed([x["hp"] for x in ms]), "actions": elapsed([x["actions"] for x in ms]),
                       "rounds": elapsed([x["rounds"] for x in ms]), "potions_consumed": sum(x["potions"] for x in ms),
                       "paired_execution_wall_s": elapsed([x["combat_wall_s"] for x in xs]),
                       "cold_restore_and_proof_wall_s": elapsed([x["wall_s"] for x in xs])}
    scores = []
    for root in pairs:
        path = next((p for p in root["assets"] if p["path"].endswith("/sn/receipt.private.json.gz")), None)
        if path is not None and root["independent_paired"]:
            data = read(checked(path)[0])
            scores.extend(x["score"]["cpu_wall_s"] for x in data["moves"] + data.get("interface_steps", []) if x.get("score"))
    modes["sn"]["official_cpu_fp32_infer_s"] = elapsed(scores)
    return modes


def main():
    if (OUT / "archive.json").exists():
        raise FileExistsError("This research run has already been sealed.")
    jobs = sorted((OUT / "jobs").glob("*.json"))
    rows = [read(p) for p in jobs]
    assert rows and all(row["active_after"] == 0 for row in rows)
    from guard import win
    survivors = [row["pid"] for row in rows if win.process_identity(row["pid"]) == row["process_identity"]]
    assert not survivors, survivors
    primary = [OUT / name for name in ("clock.json", "world-plan.json", "production.json", "pair-24.json",
                                      "branches.json", "rules.json", "leakage.json")]
    primary.extend(sorted(OUT.glob("build-*.json")))
    primary.append(CEILING0 / "weights-v2.2.json")
    refs = {}
    for path in primary:
        for ref in references(read(path)):
            refs[(ref["path"], ref["sha256"])] = ref
    sweep = [*RAW.glob("before-physical-picker-*.json"), *RAW.glob("before-final-binding-*.json")]
    for path in sorted(sweep):
        ref = pin(path)
        refs[(ref["path"], ref["sha256"])] = ref
    for row in rows:
        ref = pin(RAW / row["log"])
        refs[(ref["path"], ref["sha256"])] = ref
    for ref in refs.values():
        checked(ref)
    pair = read(OUT / "pair-24.json")
    branch = read(OUT / "branches.json")
    leak = read(OUT / "leakage.json")
    log_text = checked(leak["log"])[1].decode("utf8")
    leak_counts = json.loads(log_text[log_text.index("{"):])
    assert leak["exit"] == 0 and leak_counts["ok"] and leak_counts["not_restored"] == 0
    leak_summary = {"probes": leak_counts["probes"], "not_restored": leak_counts["not_restored"],
                    "perturbations": {key: {k: v[k] for k in ("Applied", "Passed", "Failed")}
                                       for key, v in leak_counts["perturbations"].items()}}
    archive = {"sealed": datetime.now().astimezone().isoformat(), "indexed_assets": list(refs.values()),
               "job_receipts": [{"name": p.name, "sha256": sha256(p.read_bytes()).hexdigest()} for p in jobs],
               "jobs": len(rows), "active_after": sum(row["active_after"] for row in rows), "surviving_worker_pids": survivors,
               "nonzero_job_exits": [{"module": r["module"], "args": r["args"], "log": r["log"], "exit": r["exit"]}
                                      for r in rows if r["exit"] != 0],
               "paired_by_category": Counter(r["category"] for r in pair["results"] if r["independent_paired"]),
               "branch_c": Counter(r["outcome"].get("c_proof", {}).get("status", "not_observed") for r in branch["records"]),
               "official_leakage": leak_summary,
               "statistics": statistics(pair["results"])}
    save(OUT / "archive.json", archive)
    print(json.dumps({k: v for k, v in archive.items() if k not in ("indexed_assets", "job_receipts")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
