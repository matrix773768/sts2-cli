"""Portable table check. Standard library only, no model or original battle assets."""

import csv, json, sys
from collections import defaultdict
from pathlib import Path
from statistics import mean
from math import isclose


def verify(doc):
    def rows(name):
        with (doc / name).open(encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    def close(a, b):
        assert isclose(float(a), float(b), abs_tol=2e-6), (a, b)

    def result(name):
        return json.loads((doc / name).read_text("utf-8"))

    menu = rows("C-ROOTS64.csv")
    assert len(menu) == len(set(t["owner"] for t in menu)) == 408
    signed = result("SIGNED.json")
    assert sum(int(r["n"]) for r in menu) == signed["rows"]
    for k in ["regret", "clipped_regret"]:
        close(mean(float(r[k]) for r in menu), signed[k][0])
    paired = [r for r in menu if int(r["pair_n"])]
    close(mean(float(r["gain"]) for r in paired), signed["paired"]["all"]["gain"][0])
    actions = rows("MOVES.csv")
    by = defaultdict(list)
    for r in actions:
        by[r["rank"]].append(r)
    assert len(actions) == 268 and len(by) == 28 and len(set(r["donor"] for r in actions)) == 26
    for m in rows("PRICE.csv"):
        k, y = m["method"], m["reference"]
        close(m["action_mae"], mean(abs(float(r[y]) - float(r[k])) for r in actions))
        regret = []
        for q in by.values():
            best = min(q, key=lambda t: float(t[k]))
            regret.append(float(best[y]) - min(float(t[y]) for t in q))
        close(mean(regret), m["regret"])
    outcome = rows("EXEC.csv")
    assert {r["rank"] for r in outcome} == set(by) and len(outcome) == 28
    for k, vals in result("EXEC.json").items():
        close(vals[0], mean(float(t[k]) for t in outcome))
    for r in outcome:
        close(float(r["first_gain"]) + float(r["inner_gain"]), float(r["E0"]) - float(r["E2"]))
        close(r["over_old"], float(r["old2"]) - float(r["E2"]))
        close(r["over_T1"], float(r["T1"]) - float(r["E2"]))
    times = rows("TIME-ROOTS.csv")
    assert len(times) == 448
    for m in rows("TIME.csv"):
        selected = [t for t in times if t["mode"] == m["mode"]]
        assert len(selected) == 112
        close(m["ms"], mean(int(t["ns"]) / 1e6 for t in selected))
        close(
            m["net_us"],
            sum(int(t["net_ns"]) for t in selected)
            / sum(int(t["net_calls"]) for t in selected)
            / 1000,
        )
        assert sum(int(t["tail_edges"]) for t in selected) == 4 * int(m["edges"])
    p = [t for t in rows("PRUNING.csv") if t["depth"] == "2"]
    assert sum(int(r["all_calls"]) - int(r["calls"]) for r in p) == 16541
    assert len(rows("COST.csv")) == 140
    print("PASS: signed, paired, all 268 moves, conditional outcomes, timed rows and early exits")


if __name__ == "__main__":
    verify(
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "docs/combat-nnue-1"
    )
