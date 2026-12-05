"""Freeze the 12J training-entry catalog and the allowed new source range."""
from collections import Counter
from datetime import datetime
from pathlib import Path

from prod_paths import ASSET, FRESH, HARD, LEARN, OUT, PINS, REPO, ROOMS, TRAIN, checked, read, seal, sha, split, write


def prepare():
    legacy = LEARN / "train-O96.json"
    panel = LEARN / "train-panel.json.gz"
    archived = read(legacy)
    frozen = read(panel)
    assert archived["complete"] and archived["teacher_budget"] == "O96"
    assert archived["identity"]["panel"] == sha(panel)
    assert archived["identity"]["protocol"] == sha(LEARN / "protocol.json")
    assert archived["identity"]["teacher"] == "old C"
    assert all(archived["counts"][room]["verified"] == 8192 for room in ROOMS)

    # Only identity policies are read for sealed confirmation panels.
    blocked = list(read(REPO / "experiments/m1-rep-12h-night/protocol.json")["splits"].values())
    protocol = read(LEARN / "protocol.json")
    blocked += [*protocol["independent_sources"].values(), (4294800000,10016),
                (4294900000,4096), (4294910000,64), (4294810000,16)]
    assert all(start >= sum(FRESH) or start + n <= FRESH[0] for start, n in [TRAIN, *blocked])
    assert sum(FRESH) < 2**32
    excluded = set()
    for name in ("panel.json", "natural-panel.json"):
        for entries in read(HARD / name)["panels"].values():
            excluded.update(e["job"]["seed"] for e in entries)
    cases = REPO / "experiments/m1-rep-12h-night/physical-decision-review.md"
    import re
    excluded.update(map(int, re.findall(r"\b42\d{8}\b", cases.read_text(encoding="utf-8"))))

    ordered = sorted((dict(e, room=room) for room, rows in frozen["panels"].items() for e in rows),
                     key=lambda e: (e["source"], e["seed"], e["offset"]))
    assert len(ordered) == 16384
    assert len({(e["seed"], e["offset"]) for e in ordered}) == len(ordered)
    for i, row in enumerate(ordered):
        assert TRAIN[0] <= row["seed"] < sum(TRAIN)
        assert row["seed"] not in excluded
        row.update(natural_shard=i // 8, natural_row=i % 8, split=split(row["seed"]))
    source_policy = dict(legacy_receipt=sha(legacy), legacy_panel=sha(panel), new_seed_range=list(FRESH),
                         reserved_ranges=[list(r) for r in blocked], explicit_exclusions=sorted(excluded),
                         legacy_training_range=list(TRAIN), legacy_worlds=len({e["seed"] for e in ordered}),
                         legacy_rooms=dict(Counter(e["room"] for e in ordered)))
    source_hash = seal(OUT / "source-contract.json", source_policy)
    data = dict(identity=source_hash, rooms=list(ROOMS), sources=frozen["sources"],
                natural=archived["files"], entries=ordered)
    file = OUT / "legacy-catalog.json.gz"
    # A byte-bound index is small enough to regenerate from the two receipts.
    if file.exists():
        assert read(file) == data
    else:
        write(file, data, sync=True)
    print("Legacy entrances", len(ordered), "worlds", source_policy["legacy_worlds"],
          "catalog", sha(file), flush=True)


if __name__ == "__main__":
    prepare()
