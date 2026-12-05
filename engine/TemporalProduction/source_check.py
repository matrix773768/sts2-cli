"""Exercise the frozen source generator on the first reusable eight-world block."""
from prod_paths import FRESH, OUT, write
from source_pool import SourceSupply

if __name__ == "__main__":
    source = SourceSupply(1)
    ref, entries, counts, status, rollout, replay = source.block(FRESH[0])
    assert sum(status.values()) == 8
    assert all(FRESH[0] <= e["seed"] < FRESH[0]+8 for e in entries)
    write(OUT/"first-source-check.json",dict(source=ref, counts=counts, statuses=status,
                                            rollout_ns=rollout, replay_ns=replay),sync=True)
    print(counts,status,"play / replay seconds",rollout/1e9,replay/1e9,flush=True)
