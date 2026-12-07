"""Estimate paired Boss combat performance, stratified by unique source world."""
from collections import Counter
from time import perf_counter

import numpy as np

from ceiling02_paths import OUT, RAW, checked, read, save
from ceiling1_panel import BOSSES

N_BOOT = 20000
METRICS = ("win_difference", "hp_difference", "potions_difference")
TERMINAL = {"native_win", "native_death"}


def route(row, key):
    attempt = row.get("attempts", {}).get(key, {})
    if attempt.get("status") not in TERMINAL:
        return None
    terminal = attempt["terminal"]
    if key == "sn":
        cold = row["attempts"].get("sn_cold", {})
        if (cold.get("status") not in TERMINAL or terminal != cold.get("terminal") or
                attempt["root"] != cold.get("root") or attempt["root"] != row["attempts"]["jb"].get("root")):
            return None
    assert terminal["hp"] == 0 if not terminal["win"] else terminal["hp"] > 0
    return terminal


def outcome_cell(a, b):
    return ("JB_win" if a["win"] else "JB_death") + ("_SN_win" if b["win"] else "_SN_death")


def intervals(samples, rng):
    selected = []
    by_boss = {}
    for boss, data in samples.items():
        if not data:
            by_boss[boss] = None
            continue
        values = np.asarray(data)
        draws = rng.integers(len(values), size=(N_BOOT, len(values)))
        means = values[draws].mean(axis=1)
        by_boss[boss] = summary(values.mean(axis=0), means)
        selected.append((values.mean(axis=0), means))
    if len(selected) != len(BOSSES):
        return by_boss, None
    return by_boss, summary(np.mean([x[0] for x in selected], axis=0), np.mean([x[1] for x in selected], axis=0))


def summary(point, replicates):
    bounds = np.quantile(replicates, [0.025, 0.975], axis=0)
    return {m: {"mean": float(v), "ci95": [float(a), float(b)]}
            for m, v, a, b in zip(METRICS, point, bounds[0], bounds[1], strict=True)}


def mean(values):
    return sum(values) / len(values) if values else None


def selection_summary(rows):
    result = {}
    for boss in BOSSES:
        groups = {}
        for label, paired in (("verified", True), ("unverified", False)):
            targets = [q for q in rows if q["encounter"] == boss and q["paired"] == paired]
            settled = [entry["source_jb"] for entry in targets if entry["source_jb"] is not None]
            groups[label] = {"n": len(targets), "rust_labeled": len(settled),
                             "rust_entry_hp": mean([r["entry_hp"] for r in settled]),
                             "rust_wins": sum(r["win"] for r in settled), "rust_end_hp": mean([r["hp"] for r in settled])}
        result[boss] = groups
    return result


def collect():
    attempts = {}
    for p in sorted(OUT.glob("launch-*.json")):
        path = RAW / read(p)["directory"]
        for row_path in path.glob("*/result.json"):
            row = read(row_path)
            assert row["id"] not in attempts
            attempts[row["id"]] = row
    return attempts


def analysis():
    start = perf_counter()
    rng = np.random.default_rng(161114)
    panel = read(OUT / "panel.json")
    entries = read(checked(panel["entries"])[0])
    assert len({e["seed"] for e in entries}) == len(entries)
    attempts = collect()
    assert set(attempts) <= {e["id"] for e in entries}
    rows = []
    reviews = []
    for entry in entries:
        key = entry["id"]
        receipt = attempts.get(key, {})
        paired = bool(receipt.get("independent_paired"))
        jb = route(receipt, "jb")
        sn = route(receipt, "sn")
        if paired:
            assert jb is not None and sn is not None
        target = {
            "id": key, "source": entry["seed"], "encounter": entry["encounter"], "cohort": entry["cohort"],
            "paired": paired, "attempted": bool(receipt), "source_jb": entry["original_result"], "jb": jb, "sn": sn,
            "attempts": {mode: q["status"] for mode, q in receipt.get("attempts", {}).items()},
            "timing": {mode: {k: q[k] for k in ("wall_s", "combat_wall_s", "timing") if k in q}
                       for mode, q in receipt.get("attempts", {}).items()},
        }
        rows.append(target)
        if not paired:
            continue
        tags = []
        if not jb["win"] and sn["win"]:
            tags.append("jb_death_sn_win")
        if jb["win"] and not sn["win"]:
            tags.append("jb_win_sn_death")
        if jb["win"] and sn["win"] and abs(sn["hp"] - jb["hp"]) >= 10:
            tags.append("common_win_hp_gap_ge_10")
        if abs(sn["potions"] - jb["potions"]) >= 1:
            tags.append("potions_gap_ge_1")
        if abs(sn["rounds"] - jb["rounds"]) >= 3:
            tags.append("rounds_gap_ge_3")
        if tags:
            reviews.append(dict(target, tags=tags, proofs=receipt["assets"]))
    groups = {}
    samples = {}
    for boss in BOSSES:
        all_rows = [r for r in rows if r["encounter"] == boss]
        complete = [r for r in all_rows if r["paired"]]
        paired = [(r["jb"], r["sn"]) for r in complete]
        samples[boss] = [(int(b["win"]) - int(a["win"]), b["hp"] - a["hp"], b["potions"] - a["potions"]) for a,b in paired]
        outcomes = Counter(outcome_cell(a, b) for a,b in paired)
        common_wins = [(r["source_jb"]["entry_hp"], a, b) for r, (a,b) in zip(complete, paired, strict=True) if a["win"] and b["win"]]
        lower = upper = 0
        for r in all_rows:
            a, b = r["jb"], r["sn"]
            lower += (int(b["win"]) if b else 0) - (int(a["win"]) if a else 1)
            upper += (int(b["win"]) if b else 1) - (int(a["win"]) if a else 0)
        groups[boss] = {
            "assigned": len(all_rows), "attempted": sum(r["attempted"] for r in all_rows),
            "verified": len(paired), "four_cells": outcomes,
            "mean_terminal_hp_jb": mean([a["hp"] for a, _ in paired]),
            "mean_terminal_hp_sn": mean([b["hp"] for _, b in paired]),
            "potions_jb": sum(a["potions"] for a, _ in paired), "potions_sn": sum(b["potions"] for _, b in paired),
            "common_wins": {"n": len(common_wins), "jb_loss": mean([h-a["hp"] for h,a,b in common_wins]),
                            "sn_loss": mean([h-b["hp"] for h,a,b in common_wins]),
                            "loss_reduction_sn": mean([b["hp"]-a["hp"] for h,a,b in common_wins])},
            "win_diff_sensitivity": [lower / len(all_rows), upper / len(all_rows)] if all_rows else None,
        }
    group_ci, all_equal = intervals(samples, rng)
    for boss, estimates in group_ci.items():
        groups[boss]["paired"] = estimates
    all_paired = [r for r in rows if r["paired"]]
    common = [(r["source_jb"]["entry_hp"], r["jb"]["hp"], r["sn"]["hp"]) for r in all_paired if r["jb"]["win"] and r["sn"]["win"]]
    cw_by_boss = [groups[boss]["common_wins"]["loss_reduction_sn"] for boss in BOSSES]
    times = {}
    for mode in ("jb", "sn", "sn_cold"):
        metrics = [(r["timing"][mode], r["paired"]) for r in rows if mode in r["timing"]]
        times[mode] = {
            "attempts": len(metrics), "wall_s_sum": sum(m["wall_s"] for m, _ in metrics),
            "paired_mean_wall_s": mean([m["wall_s"] for m, paired in metrics if paired]),
            "paired_mean_combat_s": mean([m["combat_wall_s"] for m, paired in metrics if paired]),
        }
        for key in ("restoration_s", "prefix_execute_s", "combat_execute_s", "sn_infer_s", "sn_infer_calls"):
            times[mode][key] = sum(m.get("timing", {}).get(key, 0) for m, _ in metrics)
            times[mode][f"paired_mean_{key}"] = mean([m.get("timing", {}).get(key, 0) for m, paired in metrics if paired])
    failures = [{"id": row["id"], "source": row["source"], "encounter": row["encounter"],
                 "attempted": row["attempted"], "receipt": attempts.get(row["id"])}
                for row in rows if not row["paired"]]
    cohorts = [read(p) for p in sorted(OUT.glob("cohort-*.json"))]
    wall = sum(c["wall_s"] for c in cohorts)
    result = {
        "assigned": len(rows), "attempted": len(attempts), "verified": len(all_paired),
        "by_boss": groups, "equal_boss": all_equal,
        "four_cells": Counter(outcome_cell(r["jb"], r["sn"]) for r in all_paired),
        "equal_hp_contribution_by_cell": {
            cell: mean([sum(r["sn"]["hp"] - r["jb"]["hp"] for r in all_paired
                            if r["encounter"] == boss and outcome_cell(r["jb"], r["sn"]) == cell)
                        / groups[boss]["verified"] for boss in BOSSES])
            for cell in ("JB_win_SN_win", "JB_death_SN_win", "JB_win_SN_death", "JB_death_SN_death")
        } if all(g["verified"] for g in groups.values()) else None,
        "equal_win_sensitivity": [mean([g["win_diff_sensitivity"][i] for g in groups.values()]) for i in range(2)]
                if all(g["win_diff_sensitivity"] for g in groups.values()) else None,
        "common_wins": {"n": len(common), "pooled_jb_loss": mean([h-a for h,a,b in common]),
                        "pooled_sn_loss": mean([h-b for h,a,b in common]), "pooled_loss_reduction_sn": mean([b-a for h,a,b in common]),
                        "equal_boss_loss_reduction_sn": mean(cw_by_boss) if all(x is not None for x in cw_by_boss) else None},
        "selection": selection_summary(rows),
        "cost": {"modes": times, "cohort_wall_s": wall, "verified_per_min": 60 * len(all_paired) / wall if wall else None},
        "bootstrap": {"resamples": N_BOOT, "seed": 161114, "unit": "unique source world within each Boss", "interval": "paired percentile"},
        "analysis_s": perf_counter() - start,
    }
    save(OUT / "outcome-index.json", rows)
    save(OUT / "review-index.json", {"thresholds": {"common_win_hp": 10, "potions": 1, "rounds": 3},
                                    "counts": Counter(tag for row in reviews for tag in row["tags"]), "cases": reviews})
    save(OUT / "unverified.json", failures)
    save(OUT / "statistics.json", result)
    print("assigned", len(rows), "attempted", len(attempts), "verified", len(all_paired))
    print(result["equal_boss"])


if __name__ == "__main__":
    analysis()
