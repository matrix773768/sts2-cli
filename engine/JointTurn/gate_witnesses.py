"""Locate the first physical divergence in the completed reveal ablation panel."""
from collections import Counter

from rollouts import BUILD, OUT, RAW, bindings, p, read, write


def load_arm(stage, arm, first, size):
    rows = []
    for seed in range(first, first + size, 4):
        part = p.load(RAW / stage / arm / f"{seed}.json.gz")
        assert part["native_verified"]
        rows.extend(part["rows"])
    assert [r["world"] for r in rows] == list(range(first, first + size))
    return rows


def decision_at(row, step):
    for menu in reversed(row["menus"]):
        origin = menu["step"]
        if origin > step:
            continue
        if origin == step:
            for key in ("committed_replan", "actual_reveal", "chosen"):
                if key in menu:
                    return key, menu
            return "fallback", menu
        if "chosen" in menu:
            route = menu["candidates"][menu["chosen"]]
            if step < origin + len(route):
                return "continued_C", menu
        return "no_query", None
    return "no_query", None


def compare(rows, base, trial):
    counts = Counter()
    cases = []
    for a, b in zip(rows[base], rows[trial], strict=True):
        step = next((i for i, (x, y) in enumerate(zip(a["actions"], b["actions"])) if x != y), None)
        if step is None:
            assert a["actions"] == b["actions"] and a["status"] == b["status"]
            counts["identical"] += 1
            continue
        left, left_menu = decision_at(a, step)
        right, right_menu = decision_at(b, step)
        outcome = "gain" if b["clear"] > a["clear"] else "loss" if b["clear"] < a["clear"] else "unchanged"
        counts[f"{left} / {right} / {outcome}"] += 1
        if outcome != "unchanged":
            cases.append(dict(world=a["world"], step=step, comparison=trial + "-" + base,
                prefix=a["actions"][:step], outcome=outcome,
                base=dict(kind=left, menu=left_menu, action=a["actions"][step], status=a["status"], settlements=a["settlements"]),
                trial=dict(kind=right, menu=right_menu, action=b["actions"][step], status=b["status"], settlements=b["settlements"])))
    return dict(counts), cases


def main():
    gate = read(OUT / "diagnostic-gate-ablations.json")
    pause = read(OUT / "diagnostic-pause-index.json.gz")
    first, size = gate["first"], gate["worlds"]
    assert first + size <= pause["untouched_seed_reservation"][0]
    rows = {"B": load_arm("independent-act-capped-replay", "B", first, size)}
    for variant in ("shadow", "reveal", "refund"):
        rows[variant] = load_arm("diagnosis-gate-" + variant, "B", first, size)
    report = {}
    selected = []
    for base, trial in (("B", "reveal"), ("shadow", "reveal"), ("reveal", "refund")):
        counts, cases = compare(rows, base, trial)
        report[trial + "-" + base] = counts
        for outcome in ("gain", "loss"):
            matches = [case for case in cases if case["outcome"] == outcome]
            selected.extend(matches[:2])
    for case in selected:
        jobs = [dict(seed=case["world"], native_tape=case["prefix"] + [case[key]["action"]]) for key in ("base", "trial")]
        states = [next(v for step, _, _, _, v in result["obs"] if step == case["step"])
                  for result in p.wire.simulate(jobs, BUILD / "teacher-full.exe")]
        assert len(states) == 2 and states[0] == states[1]
        case["public"] = states[0]
        legal = [action for action, _, _ in case["public"]["legal"]]
        assert all(case[key]["action"] in legal for key in ("base", "trial"))
    artifact = RAW / "diagnosis-gate-first-divergence.json.gz"
    write(artifact, selected)
    write(OUT / "diagnostic-gate-first-divergence.json", dict(worlds=size, first=first,
        first_divergence=report, artifact=bindings(artifact), witnesses=[
            {k: v for k, v in case.items() if k in ("world", "step", "comparison", "outcome")}
            | {k: {q: case[k][q] for q in ("kind", "action", "status")} for k in ("base", "trial")}
            for case in selected]))


if __name__ == "__main__":
    main()
