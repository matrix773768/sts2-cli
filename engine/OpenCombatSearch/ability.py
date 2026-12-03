"""Source-world paired outcome inference and query/turn coverage on the native ledger."""

from bisect import bisect_left
from collections import Counter, defaultdict
from runner import *
from statistics_value import clustered


def ratios(a, b):
    return a / b if b else None


def summarize(row, tally, hist):
    tally.update(
        fights=1,
        hp=row["hp"],
        loss=row["entry"] - row["hp"],
        wins=int(row["win"]),
        deaths=int(not row["win"]),
        potions=row["potions"],
    )
    tape = tuple(a[1] for a in row["actions"])
    turns = {bisect_left(row["C_steps"], a[0]): [set(), set(), set()] for a in row["actions"]}
    for m in row["menus"]:
        stats = m["stats"]
        opts = m["options"]
        chosen = m.get("chosen")
        c = {o["state"] for o in opts if not row["states"][o["state"]].get("terminal")}
        ends = {o["state"] for o in opts}
        if "root_tried" in stats:
            limited = (
                stats["attempts"]
                - len(opts)
                - stats["duplicates"]
                - stats["chance"]
                - stats["invalid"]
            )
            assert 0 <= limited <= stats["budget_frontiers"]
            tally.update(
                path_budget_stop=limited,
                unstarted_budget_frontiers=stats["budget_frontiers"] - limited,
            )
        if not opts:
            causes = [
                k
                for k in (
                    "chance",
                    "budget_frontiers",
                    "invalid",
                    "legacy_root_gate",
                    "unlisted",
                    "belief_change",
                    "ambiguous_drop",
                )
                if stats.get(k)
            ]
            hist["zero_exit_combinations"]["+".join(causes) or "no_reported_exit"] += 1
        turn = turns[bisect_left(row["C_steps"], m["step"])]
        turn[0].update(c)
        turn[1].update(ends)
        turn[2].update(tape[: m["step"]] + tuple(o["actions"]) for o in opts if o["state"] in c)
        hist["query_candidates"][len(opts)] += 1
        hist["query_C"][len(c)] += 1
        tally.update({"native_" + k: int(v) for k, v in stats.items() if k != "has_reference"})
        tally.update(
            queries=1,
            candidates=len(opts),
            query_zero=not opts,
            query_zero_C=not c,
            comparable=len(opts) >= 2,
            distinct_endpoint_comparable=len(ends) >= 2,
            deployable=chosen is not None,
            no_reference=not m["has_reference"],
            no_reference_with_options=(not m["has_reference"] and bool(opts)),
            score_only="score_only" in m,
            changed=chosen is not None and chosen != 0,
            changed_first_native=(
                chosen is not None and opts[chosen]["actions"][0] != opts[0]["actions"][0]
            ),
            reference_random=any(p.get("reference") for p in m.get("prefixes", [])),
            budget_query=stats.get("budget_frontiers", 0) > 0,
            chance_query=stats.get("chance", 0) > 0,
            generation_ns=m["generation_ns"],
            inference_ns=m.get("inference_ns", 0),
            scored_queries="w" in m,
            scored_options=len(m.get("w", [])),
            scored_nonterminal=(
                sum(not row["states"][o["state"]].get("terminal") for o in opts) if "w" in m else 0
            ),
        )
    for c, e, paths in turns.values():
        hist["turn_retained_nonterminal_paths"][len(paths)] += 1
        tally["turn_retained_nonterminal_paths"] += len(paths)
        tally.update(
            turns=1,
            turn_zero=not e,
            turn_zero_C=not c,
            turn_unique_C=len(c),
            turn_unique_endpoints=len(e),
        )
        hist["turn_C"][len(c)] += 1
        hist["turn_endpoints"][len(e)] += 1


def finish(a, h):
    rate = lambda x, y: ratios(a[x], a[y])
    return dict(
        counts=dict(a),
        hist={k: dict(sorted(v.items())) for k, v in h.items()},
        admission=rate("native_admitted", "native_legal"),
        zero_query=rate("query_zero", "queries"),
        zero_C_query=rate("query_zero_C", "queries"),
        zero_turn=rate("turn_zero", "turns"),
        zero_C_turn=rate("turn_zero_C", "turns"),
        distinct_C_per_turn=rate("turn_unique_C", "turns"),
        comparable=rate("comparable", "queries"),
        distinct_endpoint_comparable=rate("distinct_endpoint_comparable", "queries"),
        deployable=rate("deployable", "queries"),
        changed_all=rate("changed", "queries"),
        changed_deployable=rate("changed", "deployable"),
        steps_per_fight=rate("native_steps", "fights"),
        scored_C_per_second=ratios(a["scored_nonterminal"] * 1e9, a["inference_ns"]),
        mean_hp=rate("hp", "fights"),
        mean_loss=rate("loss", "fights"),
        win_rate=rate("wins", "fights"),
    )


def main(stage, split, n):
    base = roots(split, n)
    expected = {(j["seed"], len(j["prefix"])) for j, f in base}
    receipts = {}
    arms = {}
    coverage = {}
    worlds = set()
    for arm in "ABCDE":
        folder = LOG / stage / arm
        receipts[arm] = read(folder / "clock.json")
        counts = defaultdict(Counter)
        hist = defaultdict(lambda: defaultdict(Counter))
        rows = {}
        for p in sorted(folder.glob("*.gz")):
            for r in read(p)["rows"]:
                k = (r["world"], r["entry_step"])
                assert k not in rows
                worlds.add(k[0])
                rows[k] = {
                    key: r[key]
                    for key in (
                        "world",
                        "entry_step",
                        "floor",
                        "hp",
                        "entry",
                        "win",
                        "potions",
                        "room",
                        "belt",
                    )
                }
                room = "ordinary" if r["room"] in ("Normal", "Weak") else r["room"]
                d = len(r["deck"])
                for group in (
                    "all",
                    "room/" + room,
                    "deck/" + ("<=12" if d <= 12 else "13-16" if d <= 16 else "17+"),
                ):
                    summarize(r, counts[group], hist[group])
        assert rows.keys() == expected
        arms[arm] = rows
        coverage[arm] = {k: finish(c, hist[k]) for k, c in counts.items()}
    assert len(worlds) == n
    contrasts = {}
    ordered = sorted(expected)
    absolute = {
        a: {
            metric: clustered([k[0] for k in ordered], [float(rows[k][metric]) for k in ordered])
            for metric in ("hp", "win")
        }
        for a, rows in arms.items()
    }
    for l, r in ("BA", "CA", "DA", "EA", "CB", "ED", "DB", "EC", "EB"):
        x, y = arms[l], arms[r]

        def compare(ks):
            one = lambda f: clustered([k[0] for k in ks], [f(x[k], y[k]) for k in ks])
            return dict(
                hp=one(lambda a, b: a["hp"] - b["hp"]),
                win=one(lambda a, b: int(a["win"]) - int(b["win"])),
                rescue=sum(x[k]["win"] and not y[k]["win"] for k in ks),
                new_death=sum(y[k]["win"] and not x[k]["win"] for k in ks),
            )

        groups = {
            "all": ordered,
            "empty_entry": [k for k in ordered if not x[k]["belt"]],
            "both_no_potion": [k for k in ordered if not x[k]["potions"] and not y[k]["potions"]],
        }
        contrasts[l + "-" + r] = {name: compare(ks) for name, ks in groups.items() if ks}
    interaction = {
        metric: clustered(
            [k[0] for k in ordered],
            [
                float(arms["E"][k][metric])
                - float(arms["C"][k][metric])
                - float(arms["D"][k][metric])
                + float(arms["B"][k][metric])
                for k in ordered
            ],
        )
        for metric in ("hp", "win")
    }
    write(
        LOG / (stage + "-settlements.json.gz"),
        [dict(root=k, arms={a: arms[a][k] for a in arms}) for k in ordered],
    )
    write(
        OUT / (stage + "-outcomes.json"),
        dict(
            stage=stage,
            split=split,
            worlds=n,
            fights=len(expected),
            clocks=receipts,
            absolute=absolute,
            contrasts=contrasts,
            interaction=interaction,
        ),
    )
    write(OUT / (stage + "-coverage.json"), coverage)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
