"""Verify disjoint natural tapes and all linked evidence. Historical models are read-only."""

import gzip, hashlib, json, sys, time, concurrent.futures, collections
from pathlib import Path
import orjson
from encode import ASSETS, DATA, OUT, MODELS, REPO

sys.path.insert(0, str(REPO / "tools"))
import research_assets as assets


def read(path):
    data = path.read_bytes()
    return orjson.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def write(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf8")


def verify_group(record):
    tally = collections.Counter()
    for e in record["shards"]:
        path = assets.verify(e)
        first = int(path.name.split(".")[0])
        worlds = read(path)
        assert [w["world"] for w in worlds] == list(range(first, first + len(worlds)))
        for w in worlds:
            high = -1
            tape = w["tape"]
            for f in w["settled"]:
                steps = [a[0] for a in f["actions"]]
                assert steps == list(range(f["entry_step"], steps[-1] + 1)) and steps[0] > high
                high = steps[-1]
                assert tape[steps[0] : high + 1] == [a[1] for a in f["actions"]]
                assert (f["hp"] > 0) == f["win"]
                assert all(
                    steps[0] <= s <= high
                    and b["terminal"] is None
                    and b["round"] >= 2
                    and b["phase"] == "PlayerTurnStart"
                    for s, b in f["cs"]
                )
                tally["fights"] += 1
                tally["cs"] += len(f["cs"])
        tally["worlds"] += len(worlds)
    assets.verify(record["resource"])
    return (record["split"], tally)


def main():
    sealed = read(OUT / "sealed.json")
    old = read(OUT / "acceptance-full.json")
    for entry in [
        *sealed["models"].values(),
        *old["frozen"].values(),
        old["engine"],
        old["collector"],
        read(OUT / "search2-acceptance.json")["native"],
    ]:
        assets.verify(entry)
    indices = [
        r
        for name in ("experience-index.json.gz", "search2-experience-index.json.gz")
        for r in read(OUT / name)
    ]
    bases = dict(
        train=(4200000000, 38000),
        dev=(4210000000, 512),
        confirm=(4220000000, 512),
        confirm2=(4230000000, 512),
        pilot=(4199999990, 2),
    )
    split_totals = {}
    all_starts = set()
    for split, (start, count) in bases.items():
        ids = [
            int(Path(entry["path"]).name.split(".")[0])
            for r in indices
            if r["split"] == split
            for entry in r["shards"]
        ]
        assert sorted(ids) == list(range(start, start + count, 8))
        worlds = set(range(start, start + count))
        assert not all_starts & worlds
        all_starts.update(worlds)
    assert 4015134112 not in all_starts
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for split, total in pool.map(verify_group, indices):
            split_totals.setdefault(split, collections.Counter()).update(total)
    for split, total in split_totals.items():
        inv = read(OUT / ("search2-inventory.json" if split == "confirm2" else "inventory.json"))[
            split
        ]
        assert (total["worlds"], total["fights"], total["cs"]) == (
            inv["worlds"],
            inv["fights"],
            inv["C"],
        )
        assert inv.get("draw_mismatch", 0) == inv.get("deck_changed_before_c", 0) == 0
    logs = ASSETS / "experiment-logs/rep12a-v1"
    names = [
        "all-candidate-continuations.json.gz",
        "confirm-predictions.json.gz",
        "case-menus.json.gz",
        "common-menu-ranks.json.gz",
        "strict-development.json.gz",
        "salt-acceptance.json.gz",
        "acceptance.json.gz",
        *[f"live2-{n}.json.gz" for n in [0, 4096, 262144]],
    ]
    invalid = [logs / "live-0.json.gz", logs / "live-4096.json.gz", *sorted(logs.glob("failure-*"))]
    archive = dict(
        formal_models=sealed["models"],
        pilot_models=[
            assets.entry(p)
            for p in sorted(MODELS.glob("*pilot.pt")) + sorted(MODELS.glob("pre-draw*.pt"))
        ],
        source_models=old["frozen"],
        collector=old["collector"],
        resource_replay=assets.entry(
            assets.resolve("engine-builds/rep12a-v1/target/release/rep12a_resources.exe")
        ),
        accepted_search=read(OUT / "search2-acceptance.json")["native"],
        ledgers=[assets.entry(logs / k) for k in names],
        invalid_first_panel=[assets.entry(p) for p in invalid],
    )
    for name in ("experience-index.json.gz", "search2-experience-index.json.gz"):
        p = OUT / name
        archive[name] = dict(size=p.stat().st_size, sha256=assets.sha(p))
    source_index = OUT / "native-source-index.json.gz"
    native_sources = read(source_index)
    for entry in native_sources:
        assets.verify(entry)
    archive["native_sources"] = dict(file=source_index.name, count=len(native_sources), sha256=assets.sha(source_index))
    archive["candidate_replay"] = read(OUT / "candidate-audit.json")["ledger"]
    assets.verify(archive["candidate_replay"])
    if "--check" in sys.argv:
        assert archive == read(OUT / "archive.json")
        print("Verified external receipts and all splits", dict(split_totals))
        return
    write("archive.json", archive)
    write(
        "verification.json",
        dict(
            epoch=time.time(),
            base=read(OUT / "protocol.json")["base"],
            split_counts=split_totals,
            unique_worlds=len(all_starts),
            verified_external_files=sum(len(r["shards"]) + 1 for r in indices),
            frozen_verified=len(old["frozen"]),
            source_tapes_exact=True,
            prefixes_and_terminal_labels_exact=True,
            draw_contract_observed_exact=True,
            permanent_deck_matches_at_C=True,
        ),
    )


if __name__ == "__main__":
    main()
