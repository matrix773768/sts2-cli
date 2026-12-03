"""Verify the REP-12A shard identities actually consumed by the ordered training prefix."""

from runner import *


def main():
    oldout = REPO / "experiments/m1-rep-12a"
    parent = read(oldout / "experience-index.json.gz")
    report = {}
    for split, limit in [("train", 262144), ("dev", 3710)]:
        groups = sorted(
            (v for v in parent if v["split"] == split), key=lambda v: v["shards"][0]["path"]
        )
        remaining = limit
        used = []
        last = None
        for group in groups:
            shards = sorted(group["shards"], key=lambda x: x["path"])
            if group["counts"]["fights"] < remaining:
                remaining -= group["counts"]["fights"]
                used += shards
                continue
            for shard in shards:
                used.append(shard)
                for world in read(assets.resolve(shard["path"])):
                    for fight in world["settled"]:
                        remaining -= 1
                        last = (world["world"], fight["entry_step"])
                        if remaining == 0:
                            break
                    if not remaining:
                        break
                if not remaining:
                    break
            break
        assert not remaining and len(used) == len({x["path"] for x in used})
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            list(pool.map(assets.verify, used))
        report[split] = dict(fights=limit, shards=used, last_inclusive=last)
    write(OUT / "frozen-data-index.json.gz", report)
    verify = read(OUT / "model-seal.json")
    for model in [
        verify["old"],
        verify["legacy_executable"],
        *verify["new"].values(),
        *verify["frozen"].values(),
    ]:
        assets.verify(model)
    write(
        OUT / "frozen-verification.json",
        dict(
            shards={s: len(v["shards"]) for s, v in report.items()},
            last={s: v["last_inclusive"] for s, v in report.items()},
            parent_index_sha256=assets.sha(oldout / "experience-index.json.gz"),
            sealed_models_and_policy_hashes=True,
        ),
    )


if __name__ == "__main__":
    main()
