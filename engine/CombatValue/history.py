"""Replay donated physical actions, then execute predeclared target/order variants."""

import re, itertools
from collect import *

OLD = REPO / "experiments/m1-rep-10a1"


def run():
    root = next(x for x in json.loads((OLD / "fight-entries.json").read_bytes()) if x["floor"] == 7)
    old = json.loads((OLD / "fights/07.json").read_bytes())
    assert (root["seed"], root["enc"]) == (4015134112, "PHROG_PARASITE_ELITE")
    base = full(root["seed"], **{k: v for k, v in root.items() if k not in ("pos", "seed")}) | {
        "task": "C",
        "pct": 0,
        "measure_prefix": True,
    }
    flat = [s["physical"] for t in old["turns"] for s in t["steps"]]
    original = simulate([dict(base, force=flat)], None)[0]
    orig = original["settled"][0]
    assert orig["hp"] == old["settled"]["hp"] and [a[1] for a in orig["actions"]] == flat
    archive = []
    for turn in [1, 4, 5]:
        prefix = base["prefix"] + flat[: sum(len(t["steps"]) for t in old["turns"][: turn - 1])]
        if turn == 1:
            plans = [[(a, 0), (b, 0)] for a, b in [("Taunt", "Bash"), ("Bash", "Taunt")]]
        if turn == 4:
            plans = [
                [("Peck", 0), ("StrikeIronclad", i), ("DefendIronclad", None)] for i in range(1, 5)
            ]
        if turn == 5:
            plans = []
            for x, y in itertools.product(range(1, 5), repeat=2):
                for pair in [
                    ("Bash", "UltimateStrike"),
                    ("UltimateStrike", "Bash"),
                    ("Bash", "StrikeIronclad"),
                    ("UltimateStrike", "StrikeIronclad"),
                ]:
                    plan = [(pair[0], x), (pair[1], y)]
                    if pair[0] == "UltimateStrike" and pair[1] == "StrikeIronclad":
                        plan.append(("DefendIronclad", None))
                    plans.append(plan)
        plans = [p + [("EndTurn", None)] for p in plans]
        current = [([], p) for p in plans]
        finished = []
        while current:
            paths = list(dict.fromkeys(tuple(a) for a, p in current))
            jobs = [dict(base, prefix=prefix + list(a), detail=True, one_step=True) for a in paths]
            probes = simulate(jobs, None)
            lookup = dict(zip(paths, probes))
            more = []
            for a, p in current:
                row = lookup[tuple(a)]["rows"][0]
                board = row["board"]
                name, target = p[len(a)]
                selected = None
                for binding, raw in zip(row["physical"], row["menu"]):
                    if raw == "EndTurn" and name == raw:
                        selected = binding[2]
                        break
                    m = re.fullmatch(
                        r"PlayCard \{ hand_idx: (\d+), target: (None|Some\((\d+)\)) \}", raw
                    )
                    if (
                        m
                        and board["hand"][int(m[1])]["kind"] == name
                        and (None if m[3] is None else int(m[3])) == target
                    ):
                        selected = binding[2]
                        break
                if selected is None:
                    continue
                actions = a + [selected]
                (finished if len(actions) == len(p) else more).append((actions, p))
            current = more
        rows = simulate([dict(base, prefix=prefix, force=a) for a, p in finished], None)
        for (a, p), w in zip(finished, rows):
            f = w["settled"][0]
            assert [s[1] for s in f["actions"][: len(a)]] == a
            assert f["cs"][0][0] == len(a) - 1
            archive.append(
                dict(
                    turn=turn,
                    plan=p,
                    physical=a,
                    prefix=prefix,
                    board=f["cs"][0][1],
                    deck=[w["cards"][i] for i in f["deck"]],
                    terminal_hp=f["hp"],
                )
            )
    dest = LOG / "case-menus.json.gz"
    dest.write_bytes(gzip.compress(orjson.dumps(archive), 1))
    print("historical", orig["hp"], len(flat), len(archive), flush=True)


if __name__ == "__main__":
    run()
