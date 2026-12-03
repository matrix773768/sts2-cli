"""Compare complete native menus on paired hidden-state perturbations; attribute closed-search exits."""

from runner import *
from collections import Counter, defaultdict

OBSERVER = assets.resolve("engine-builds/rep12a1-observer-v1/target/release/rep12a1_observer.exe")


def fairness():
    basemap = {(j["seed"], len(j["prefix"])): j for j, _ in roots("dev", 64)}
    totals = Counter()
    proof = []

    def one(p):
        jobs = []
        for r in read(p)["rows"]:
            ms = r["menus"]
            if not ms:
                continue
            m = ms[(r["world"] + r["floor"]) % len(ms)]
            j = basemap[r["world"], r["entry_step"]]
            prefix = j["prefix"] + [a[1] for a in r["actions"][: m["step"]]]
            for mode in ("base", "order", "rng"):
                jobs.append(
                    dict(
                        j,
                        prefix=prefix,
                        search=True,
                        open=True,
                        witness=True,
                        one_step=True,
                        private_challenge=mode,
                    )
                )
        raw = native.simulate(jobs, None, exe=OBSERVER, extra=lambda q: 0)
        stats = Counter()
        ledger = []
        for i in range(0, len(raw), 3):
            triple = raw[i : i + 3]

            def interface(w):
                m = w["search_log"][0]
                d = w["rows"][0]
                return (
                    [d[k] for k in ("board", "full_menu", "native", "logits")],
                    {k: v for k, v in m.items() if k != "generation_ns"},
                )

            x, y, z = map(interface, triple)
            assert x == y == z, (jobs[i]["seed"], len(jobs[i]["prefix"]))
            active = len(x[0][0]["bag"]) >= 2
            m = x[1]
            stats.update(roots=1, actual_order_swaps=active, rng_changes=1, options=m["count"])
            ledger.append(
                dict(
                    world=jobs[i]["seed"],
                    floor=jobs[i]["floor"],
                    prefix_length=len(jobs[i]["prefix"]),
                    actual_order_swap=active,
                    matches=True,
                    count=m["count"],
                    unknown=m["stats"]["chance"],
                )
            )
        return stats, ledger

    paths = sorted((LOG / "dev-corrected" / "C").glob("*.gz"))
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for c, l in pool.map(one, paths):
            totals.update(c)
            proof.extend(l)
    write(LOG / "privacy-roots.json.gz", proof)
    write(OUT / "native-privacy.json", dict(counts=dict(totals), binary=assets.entry(OBSERVER)))


def legacy(stage, split, n):
    base = {(j["seed"], len(j["prefix"])): j for j, _ in roots(split, n)}
    result = {}
    for arm in "BD":
        dest = LOG / stage / arm

        def one(p):
            rows = read(p)["rows"]
            jobs = [dict(base[r["world"], r["entry_step"]], search=True, open=False) for r in rows]
            chosen = iter([m["chosen"] for r in rows for m in r["menus"] if "chosen" in m])
            raw = native.simulate(jobs, None, exe=OBSERVER, extra=lambda q: next(chosen))
            by = defaultdict(Counter)
            ledger = []
            for r, w in zip(rows, raw):
                assert (
                    r["actions"] == w["settled"][0]["actions"] and r["hp"] == w["settled"][0]["hp"]
                )
                assert len(r["menus"]) == len(w["search_log"])
                for exp, m in zip(r["menus"], w["search_log"]):
                    assert (
                        exp["stats"] == m["stats"]
                        and exp["step"] == m["step"]
                        and exp["count"] == m["count"]
                    )
                    assert [(o["actions"], r["states"][o["state"]]) for o in exp["options"]] == [
                        (o["actions"], o["end"]) for o in m["options"]
                    ]
                    counts = m.get("legacy_exits", [0, 0, 0])
                    names = ["left_combat", "native_binding", "strict_boundary_belief"]
                    by["extra_stops"].update(dict(zip(names, counts)))
                    by["all"]["queries"] += 1
                    if not m["count"]:
                        why = [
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
                            if m["stats"].get(k)
                        ]
                        why.extend(k for k, c in zip(names, counts) if c)
                        by["zero_causes"]["+".join(why) or "no_ranked_root"] += 1
                    if any(counts):
                        ledger.append([r["world"], r["entry_step"], m["step"], counts])
            return by, ledger

        totals = defaultdict(Counter)
        archive = []
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            for by, l in pool.map(one, sorted(dest.glob("*.gz"))):
                for k, c in by.items():
                    totals[k].update(c)
                archive.extend(l)
        result[arm] = {k: dict(c) for k, c in totals.items()}
        write(LOG / (stage + "-legacy-stops-" + arm + ".json.gz"), archive)
    write(OUT / (stage + "-legacy-stops.json"), result)


if __name__ == "__main__":
    if sys.argv[1] == "privacy":
        fairness()
    else:
        legacy(sys.argv[1], sys.argv[2], int(sys.argv[3]))
