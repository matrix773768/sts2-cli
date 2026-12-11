"""Locate mechanism and cache-boundary evidence in certified fixed-panel fights."""
from collections import Counter
from itertools import pairwise

from tp6_config import ROOT, open_pin, read, save
from tp6_production import compare
from summarize import load_rows


ZONES = ("hand", "play", "discard", "exhaust", "top", "bottom")


def cards(board):
    return [(c, 1) for zone in ZONES for c in board[zone]] + [tuple(x) for x in board["bag"]]


def inspect():
    catalog = {}
    coverage = Counter()
    totals = Counter()
    trace = load_rows(ROOT/"lifecycle-reference")[0]
    trace = {row["id"]: row["o96_profile"] for row in trace}
    compare("p-profile", "exact-shadow")
    for row in sorted(load_rows(ROOT/"exact-shadow")[0], key=lambda case: case["id"]):
        proof = read(open_pin(row["file"]))["proof"]
        assert proof["verified"] and not proof["invalid"]
        tags = {}
        def note(tag, coordinate):
            tags.setdefault(tag, coordinate)

        profiles = row["o96_profile"]
        if profiles.get("tp6_turn_resets", 0):
            note("turn_cache_reset", profiles["tp6_turn_resets"])
        if profiles.get("tp6_first_use_after_root_change", 0):
            note("first_cross_root_hit", profiles["tp6_first_use_after_root_change"])
        if trace[row["id"]].get("tp6_equal_public_distinct_rng", 0):
            note("same_public_different_rng", trace[row["id"]]["tp6_equal_public_distinct_rng"])
        for query in proof["queries"]:
            stats = query["stats"]
            totals["logical_transitions"] += stats["steps"]
            totals["known_speculative_draws"] += stats["known_draws"]
            for reason, count in stats["stops"].items():
                totals[f"stop/{reason}"] += count
                if reason in ("unknown_draw", "mechanism_rng"):
                    note(reason+"_barrier", query["step"])
            for end in (x["end"] for x in query["options"] if not x["end"].get("terminal")):
                for card, _ in cards(end):
                    if card["level"]:
                        note("upgraded_public_card", [query["step"], card["kind"], card["level"]])
                    if card["enchantments"]:
                        note("enchanted_public_card", [query["step"], card["kind"], card["enchantments"]])
                if end["exhaust"]:
                    note("exhaust_public_zone", [query["step"], end["exhaust"][0]["kind"]])

        all_actual = [(0, proof["entry"]["initial"]["board"]), *[(i, b) for i, b in proof["actual_proof"]["cs"]]]
        for (before_step, before), (after_step, after) in pairwise(all_actual):
            before_cards, after_cards = cards(before), cards(after)
            diff = sum(n for _, n in after_cards) - sum(n for _, n in before_cards)
            if diff > 0:
                additions = Counter()
                for card, n in before_cards:
                    additions[card["kind"]] -= n
                for card, n in after_cards:
                    additions[card["kind"]] += n
                note("actual_net_card_creation", [before_step, after_step, diff, dict(+additions)])
            if len(before["exhaust"]) < len(after["exhaust"]):
                note("actual_exhaust_growth", [before_step, after_step, len(before["exhaust"]), len(after["exhaust"])])
            counts, level_sums = [], []
            for population in (before_cards, after_cards):
                kinds, levels = Counter(), Counter()
                for card, copies in population:
                    kinds[card["kind"]] += copies
                    levels[card["kind"]] += copies * card["level"]
                counts.append(kinds)
                level_sums.append(levels)
            for kind in sorted(counts[0].keys() & counts[1].keys()):
                if counts[0][kind] == counts[1][kind] and level_sums[1][kind] > level_sums[0][kind]:
                    note("actual_public_card_level_change",
                         [before_step, after_step, kind, level_sums[0][kind], level_sums[1][kind]])
        for channel in ("B", "C"):
            for query in proof["conditional_"+channel]:
                for sample in query["samples"]:
                    native = sample["native_profile"]
                    totals[f"{channel}/condition_samples"] += 1
                    totals[f"{channel}/condition_actor_calls"] += native["actor_calls"]
                    totals[f"{channel}/condition_snapshot_ns"] += native["snapshot_ns"]
                    totals[f"{channel}/condition_world_ns"] += native["world_ns"]
                    totals[f"{channel}/condition_transitions"] += sample["physical"]
                    if sample["verified"] and sample.get("first_c"):
                        note(channel+"_verified_to_draw_boundary", [query["step"], sample["key"], sample["first_c"]["step"]])
        coverage.update(tags.keys())
        for tag, mark in tags.items():
            catalog.setdefault(tag, dict(case=row["id"], act=row["act"], tier=row["tier"], seed=proof["seed"],
                                         encounter=proof["query"]["enc"], evidence=row["file"], coordinate=mark))
    return dict(cases=len(trace), coverage=dict(coverage), representatives=catalog, totals=dict(totals))


if __name__ == "__main__":
    result = inspect()
    save(ROOT/"witnesses.json", result)
    for key, count in sorted(result["coverage"].items()):
        print(key, count, result["representatives"][key]["case"], flush=True)
