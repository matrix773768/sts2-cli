"""Generate new natural entrances using the already verified LOOP-1 source policy."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter, time
import sys

from large_paths import FRESH_CAP, FRESH_START, OUT, RAW, REPO, cutoff, read, save, sha
import loop1_source
from shared_paths import HARD, PINS, pinned


def source_contract():
    policies = {key: PINS[key] for key in ("greedy", "combat", "card_rewards", "outside", "outside_metadata")}
    for ref in policies.values():
        pinned(ref)
    old_splits = list(read(REPO / "experiments/m1-rep-12h-night/protocol.json")["splits"].values())
    old_splits += [(4254700000, 2048), (4294900000, 4096), (4294910000, 64),
                   (4294920000, 16000), (4294940000, 2048), (4294944096, 64)]
    assert all(not (FRESH_START < start + count and start < FRESH_START + FRESH_CAP)
               for start, count in old_splits)
    opened = {e["job"]["seed"] for name in ("panel.json", "natural-panel.json")
              for entries in read(HARD / name)["panels"].values() for e in entries}
    assert all(not FRESH_START <= seed < FRESH_START + FRESH_CAP for seed in opened)
    contract = dict(start=FRESH_START, cap=FRESH_CAP, block=8, wave=128,
                    source=policies, prior_training_ranges=[list(x) for x in old_splits],
                    dev_fingerprints={name: sha(HARD / name) for name in ("panel.json", "natural-panel.json")})
    receipt = OUT / "fresh-source-contract.json"
    if receipt.exists():
        assert read(receipt) == contract
    else:
        save(receipt, contract)
    return contract


def acquire(target, stop=None):
    spec = source_contract()
    assert 128 <= target <= FRESH_CAP and target % spec["wave"] == 0
    stop = min(cutoff("production"), stop or cutoff("production"))
    report = OUT / "fresh-source.json"
    old = read(report) if report.exists() else {}
    assert not old or old["spec"] == spec
    markers = old.get("sources", [])
    count = Counter(old.get("counts", {}))
    current = len(markers) * spec["block"]
    started = perf_counter()
    output = old
    if current >= target:
        return output
    import pipeline
    loop1_source.RAW = pipeline.RAW = pipeline.p.native.LOG = pipeline.p.wire.LOG = RAW
    with ThreadPoolExecutor(12) as workers:
        first = FRESH_START + current
        for start in range(first, FRESH_START + target, spec["wave"]):
            if time() + 45 >= stop:
                break
            for ref, rooms in workers.map(loop1_source.block, range(start, start + spec["wave"], spec["block"])):
                markers.append(ref)
                count.update(rooms)
            output = dict(spec=spec, sources=markers, counts=count, worlds=len(markers)*spec["block"],
                          wall=old.get("wall", 0.) + perf_counter() - started, target=target)
            save(report, output)
            if output["worlds"] % 1024 == 0:
                print("fresh source", output["worlds"], dict(count), flush=True)
    return output


if __name__ == "__main__":
    acquire(int(sys.argv[1]))
