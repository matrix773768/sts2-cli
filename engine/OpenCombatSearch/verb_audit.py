"""Characterize root verbs and first actions of completed open candidates without gating admission."""

import re
from collections import defaultdict, Counter
from runner import *

OLDER = set(
    "DefendIronclad Bash StrikeIronclad Taunt Peck UltimateStrike IronWave TwinStrike Cleave BodySlam HeavyBlade Thunderclap Inflame Flex".split()
)


def labels(verb, b):
    tags = [verb.split(" ", 1)[0]]
    if b["choice"]:
        tags.append("pending_choice")
    if verb.startswith("PlayCard"):
        slot = int(re.search(r"hand_idx: (\d+)", verb)[1])
        c = b["hand"][slot]
        tags.append("card/" + c["kind"])
        if c["kind"] not in OLDER:
            tags.append("outside_old_14")
        if c["enchantments"]:
            tags.append("enchanted")
        if c["affliction"] != "None":
            tags.append("afflicted")
        if c["card_type"] == "Power":
            tags.append("power")
        if c["cost"] != c["base_cost"] or c["cost_modifiers"]:
            tags.append("modified_cost")
        if min(c["cost"], c["base_cost"]) < 0:
            tags.append("special_cost")
    return tags


def main():
    torch.set_num_threads(1)
    paths = sorted((LOG / "dev-corrected" / "C").glob("*.gz"))
    rootmap = {(j["seed"], len(j["prefix"])): j for j, f in roots("dev", 64)}
    totals = defaultdict(Counter)
    witnesses = {}

    def one(p):
        expected = read(p)["rows"]
        jobs = [
            dict(rootmap[r["world"], r["entry_step"]], open=True, search=True, witness=True)
            for r in expected
        ]
        selections = [
            m.get("chosen", m.get("score_only")) for r in expected for m in r["menus"] if "w" in m
        ]
        response = iter(selections)
        worlds = native.simulate(jobs, None, exe=EXE, extra=lambda q: next(response))
        tallies = defaultdict(Counter)
        examples = {}
        for r, w in zip(expected, worlds):
            assert r["hp"] == w["settled"][0]["hp"] and r["actions"] == w["settled"][0]["actions"]
            for m in r["menus"]:
                detail = w["rows"][m["step"]]
                board = detail["board"]
                verbs = detail["full_menu"]
                assert len(verbs) == m["stats"]["legal"]
                retained = {o["actions"][0] for o in m["options"]}
                for i, verb in enumerate(verbs):
                    for tag in labels(verb, board):
                        t = tallies[tag]
                        t["legal"] += 1
                        t["admitted"] += 1
                        t["with_complete_route"] += i in retained
                        if i in retained and tag not in examples:
                            examples[tag] = dict(
                                world=r["world"],
                                entry=r["entry_step"],
                                prefix=[a[1] for a in r["actions"][: m["step"]]],
                                native=i,
                                verb=verb,
                                full_route=next(
                                    o["actions"] for o in m["options"] if o["actions"][0] == i
                                ),
                            )
        return tallies, examples

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for part, examples in pool.map(one, paths):
            for tag, c in part.items():
                totals[tag].update(c)
            for tag, w in examples.items():
                witnesses.setdefault(tag, w)
    write(
        OUT / "native-mechanisms.json",
        dict(development_worlds=64, counts=dict(totals), witnesses=witnesses),
    )


if __name__ == "__main__":
    main()
