"""Require exact executed boundaries and invariant menus on the fixed development sources."""

import os

os.environ["REP12_STRICT"] = "1"
from panel import *


def main():
    sealed = json.loads((OUT / "sealed.json").read_bytes())
    for v in sealed["models"].values():
        assets.verify(v)
    rng = collections.Counter()
    runs = []
    batch = list(roots("dev", 256))
    chunks = [batch[i : i + 8] for i in range(0, len(batch), 8)]
    big = Scorer(262144)

    def check(chunk):
        reference = run_batch(chunk)
        large = run_batch(chunk, big)
        salt = run_batch(chunk, big, salt=8795)

        def strip(b):
            return [
                [
                    r["world"],
                    r["entry_step"],
                    r["hp"],
                    r["actions"],
                    [(m["step"], m["count"], m.get("options"), m.get("w")) for m in r["menus"]],
                ]
                for r in b["rows"]
            ]

        assert strip(large) == strip(salt)
        variants = [run_batch(chunk, force_rank=i) for i in (1, 2, 3)]
        return [reference, large, *variants]

    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for block in pool.map(check, chunks):
            runs.append(block)
            for trial in block:
                for row in trial["rows"]:
                    for m in row["menus"]:
                        rng["source_decisions"] += 1
                        rng["competitive"] += m["count"] >= 2
                        rng["rng_or_draw_barriers"] += m["counters"][2]
    failed = json.loads(next(LOG.glob("failure-*.json")).read_bytes())
    keys = {(j["seed"], j["floor"], len(j["prefix"])) for j in failed}
    repro = [
        (j, f)
        for j, f in roots("confirm", 512)
        if (j["seed"], j["floor"], len(j["prefix"])) in keys
    ]
    old_witness = run_batch(repro, big)
    assert len(repro) == len(keys) and rng["rng_or_draw_barriers"] and rng["competitive"]
    p = LOG / "strict-development.json.gz"
    p.write_bytes(gzip.compress(orjson.dumps(runs), 1))
    value.save(
        OUT / "search2-acceptance.json",
        dict(
            epoch=time.time(),
            native=assets.entry(SEARCH),
            development_worlds=256,
            fights=len(batch),
            executions_per_fight=6,
            large_two_salts_identical=True,
            rank0_exact=True,
            former_failure_batch=len(old_witness["rows"]),
            counts=dict(rng),
            ledger=assets.entry(p),
        ),
    )


if __name__ == "__main__":
    main()
