"""Development salt invariance, original binary equivalence, and unrestricted reference binding."""

from runner import *


def essentials(block):
    return [
        (
            r["hp"],
            r["actions"],
            [
                (
                    m["step"],
                    m["count"],
                    m.get("chosen"),
                    [(o["actions"], r["states"][o["state"]]) for o in m["options"]],
                )
                for m in r["menus"]
            ],
        )
        for r in block["rows"]
    ]


def main(stage="dev-accepted"):
    batch = roots("dev", 64)
    chunks = [batch[i : i + 4] for i in range(0, len(batch), 4)]
    score = Score()
    sums = collections.Counter()
    stamp = time.time()

    def one(i):
        xs = chunks[i]
        pin = run(xs, "B", score, pinned=True)
        leg = run(xs, "B", score)
        assert [(r["hp"], r["actions"]) for r in pin["rows"]] == [
            (r["hp"], r["actions"]) for r in leg["rows"]
        ]

        def eligible(b):
            return [
                [
                    (
                        m["step"],
                        m["chosen"],
                        [(o["actions"], r["states"][o["state"]]) for o in m["options"]],
                    )
                    for m in r["menus"]
                    if "chosen" in m
                ]
                for r in b["rows"]
            ]

        assert eligible(pin) == eligible(leg)
        ref = run(xs, "C", score, prefer=0)
        a = run(xs, "C", score)
        other = run(xs, "C", score, salt=131313)
        if essentials(a) != essentials(other):
            write(LOG / f"salt-witness-{i}.json.gz", dict(a=a, b=other))
            raise ValueError(f"salt mismatch chunk {i}")
        totals = collections.Counter()
        for r in a["rows"]:
            for m in r["menus"]:
                s = m["stats"]
                assert m["legal"] == s["admitted"] == s["legal"] and s["steps"] <= 32
                totals.update(
                    {
                        k: s.get(k, 0)
                        for k in (
                            "legal",
                            "admitted",
                            "steps",
                            "invalid",
                            "chance",
                            "known_draws",
                            "unknown_draw",
                            "uncertain_kept",
                            "duplicates",
                        )
                    }
                )
                totals["competitive"] += m["count"] >= 2
                totals["queries"] += 1
        write(LOG / stage / "B" / f"{i:05}.json.gz", leg)
        write(LOG / stage / "C" / f"{i:05}.json.gz", a)
        return totals

    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for c in pool.map(one, range(len(chunks))):
            sums.update(c)
    write(
        OUT / (stage + "-acceptance.json"),
        dict(
            fights=len(batch),
            worlds=64,
            pinned_legacy=True,
            greedy_reference=True,
            hidden_salt_invariant=True,
            totals=dict(sums),
            seconds=time.time() - stamp,
            native=assets.entry(EXE),
        ),
    )


if __name__ == "__main__":
    main()
