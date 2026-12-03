"""Native admission tests and pinned historical identity receipts."""

from panel import *


def main():
    pins = json.loads((REPO / "experiments/m1-rep-11d/model-index.json").read_bytes())
    references = {
        k: assets.entry(assets.verify(pins[k]))
        for k in (
            "combat",
            "outside",
            "frozen_best",
            "source_latest",
            "interval_best",
            "all_time_best",
            "latest",
        )
    }
    for tag, x in pins["fixed"].items():
        references["11d-" + tag] = assets.entry(assets.verify(x))
    q = [full(4199999990 + i, infer=True, extended=True) for i in range(8)]
    score = scorer()
    old = simulate(q, score, exe=assets.verify(pins["binaries"]["rep11a_live4"]))
    new = simulate(q, score)
    fields = ["world", "status", "end", "hash", "picks", "steps", "unsupported"]
    assert [[r[k] for k in fields] for r in old] == [[r[k] for k in fields] for r in new]
    # Reserve this identity-only pilot range separately from the archived two-world prefix.
    b = list(roots("dev", 128))
    chunks = [b[i : i + 8] for i in range(0, len(b), 8)]

    def check(chunk):
        r = run_batch(chunk, Scorer(4096))
        s = run_batch(chunk, Scorer(4096), salt=9949)

        def strip(block):
            return [
                (
                    x["actions"],
                    x["hp"],
                    [
                        (m["count"], m.get("options"), m.get("chosen"), m["counters"])
                        for m in x["menus"]
                    ],
                )
                for x in block["rows"]
            ]

        assert strip(r) == strip(s)
        return r

    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        results = list(pool.map(check, chunks))
    menus = [m for blk in results for row in blk["rows"] for m in row["menus"]]
    counters = np.asarray([m["counters"] for m in menus]).sum(0).tolist()
    assert counters[2] > 0 and sum(m["count"] >= 2 for m in menus) > 0
    p = LOG / "salt-acceptance.json.gz"
    p.write_bytes(gzip.compress(orjson.dumps(results), 1))
    value.save(
        OUT / "acceptance-full.json",
        dict(
            frozen=references,
            engine=assets.entry(SEARCH),
            collector=assets.entry(EXE),
            original_eight_worlds=q[0]["seed"],
            original_identical_fields=fields,
            fights=len(b),
            dev_worlds=128,
            eligible_decisions=len(menus),
            competitive=sum(m["count"] >= 2 for m in menus),
            totals_attempt_step_rng_ambiguous_duplicate=counters,
            ledger=assets.entry(p),
        ),
    )


if __name__ == "__main__":
    main()
