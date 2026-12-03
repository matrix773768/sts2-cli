"""Index frozen weights, generated native sources, complete menus, trajectories and verification ledgers."""

from runner import *
from datetime import datetime, timezone, timedelta


def main():
    final = read(OUT / "formal-2-replay.json")
    rank = read(OUT / "formal-2-ranking.json")
    outcome = read(OUT / "formal-2-outcomes.json")
    verify = read(OUT / "native-privacy.json")
    closed = read(OUT / "formal-2-legacy-stops.json")
    assert final["shards"] == (outcome["fights"] + 3) // 4 and rank["groups"]["union"]["menus"] > 0
    assert verify["counts"]["actual_order_swaps"] > 0 and "D" in closed
    deployment = read(OUT / "deployment-parity.json")
    assert all(x["fights"] == outcome["fights"] for x in deployment["matched"].values())
    groups = {
        "models": list(MODELS.glob("*.pt")),
        "natural_worlds": list(DATA.glob("*/*.gz")),
        "native_binaries": [
            EXE,
            PINNED,
            assets.verify(deployment["binary"]),
            assets.verify(read(OUT / "reproduction.json")["rebuilt"]),
            EXE.with_name("rep12a1-first-invalid.exe"),
            assets.resolve("engine-builds/rep12a1-observer-v1/target/release/rep12a1_observer.exe"),
        ],
    }
    for name in (
        "dev-first",
        "dev-first-replay",
        "dev-accepted",
        "dev-accepted-replay",
        "dev-corrected",
        "dev-corrected-replay",
        "formal-1",
        "repaired-diagnostic",
        "repaired-diagnostic-replay",
        "formal-2",
        "formal-2-replay",
    ):
        folder = LOG / name
        groups["ledger/" + name] = [p for p in folder.rglob("*") if p.is_file()]
    groups["individual_evidence"] = [p for p in LOG.iterdir() if p.is_file()]
    source = EXE.parents[2]
    private = [
        source / "simulation",
        source / "engine",
        source.with_name("rep12a1-default-v1") / "engine",
        source.with_name("rep12a1-observer-v1") / "engine",
    ]
    groups["native_sources"] = [
        p
        for d in private
        for p in d.rglob("*")
        if p.is_file()
        and p.suffix in (".rs", ".toml", ".lock", ".json")
        and "target" not in p.parts
    ]
    groups["native_binaries"].append(
        assets.resolve("engine-builds/rep12a1-meter-v1/target/release/rep12a1_meter.exe")
    )
    meter = source.with_name("rep12a1-meter-v1") / "engine"
    groups["native_sources"].extend(
        p
        for p in meter.rglob("*")
        if p.is_file() and p.suffix in (".rs", ".toml", ".lock", ".json")
    )
    for name in ("cost-control", "cost-control-replay"):
        groups["ledger/" + name] = [p for p in (LOG / name).rglob("*") if p.is_file()]
    assert read(OUT / "cost-control.json")["certificate"]["counts"]["unique_replays"] > 0
    index = {}
    for group, files in groups.items():
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            index[group] = list(pool.map(assets.entry, sorted(files)))
    write(OUT / "asset-index.json.gz", index)
    oldout = REPO / "experiments/m1-rep-12a"
    seal = read(OUT / "model-seal.json")
    oldnet, newnet = Score().model, Score(True).model
    structure = {
        tag: dict(
            parameters=sum(v.numel() for v in net.parameters()),
            layers={k: list(v.shape) for k, v in net.state_dict().items()},
        )
        for tag, net in (("old", oldnet), ("cross", newnet))
    }
    write(
        OUT / "network-index.json",
        dict(
            models={
                **seal["new"],
                "old": seal["old"],
                "time-controls": [m for m in index["models"] if "time-control-" in m["path"]],
            },
            structures=structure,
            old_source="engine/CombatValue/train.py",
            new_source="engine/OpenCombatSearch/cross_value.py",
            target="H(C)-Hterminal, MC MSE; score H(C)-prediction",
            train=262144,
            C=862588,
            initial_seed=1201,
        ),
    )
    now = datetime.now(timezone(timedelta(hours=8)))
    start = now.replace(hour=21, minute=40, second=0, microsecond=0)
    sums = {k: dict(files=len(a), bytes=sum(p["size"] for p in a)) for k, a in index.items()}
    write(
        OUT / "archive.json",
        dict(
            base=read(OUT / "protocol.json")["base"],
            phase="REP-12A.1",
            stamp=now.isoformat(),
            elapsed_minutes=(now - start).total_seconds() / 60,
            sealed_local=datetime.fromtimestamp(seal["epoch"], now.tzinfo).isoformat(),
            completed_engine=deployment["binary"],
            formal_engine=assets.entry(EXE),
            diagnostic_observer=verify["binary"],
            frozen=read(OUT / "frozen-verification.json"),
            sources={
                "ordered_shards": "frozen-data-index.json.gz",
                "previous": "../m1-rep-12a/experience-index.json.gz",
                "old_curve": "../m1-rep-12a/curve-262144.json",
                "independent_ledger": "experiment-logs/rep12a1-v1/formal-2-settlements.json.gz",
                "ranks": "experiment-logs/rep12a1-v1/formal-2-common-scores.json.gz",
                "training": "REP-12A-only. No new search labels, historical labels or confirmation outcomes used for training or selection.",
            },
            source_hashes={
                n: assets.sha(REPO / n)
                for n in (
                    "engine/CombatValue/train.py",
                    "engine/CombatValue/encode.py",
                    "engine/OpenCombatSearch/cross_value.py",
                    "engine/OpenCombatSearch/build_open.py",
                    "engine/OpenCombatSearch/open.rs",
                    "engine/OpenCombatSearch/dispatch.rs",
                )
            },
            external_index=dict(
                path="asset-index.json.gz", sha256=assets.sha(OUT / "asset-index.json.gz")
            ),
            roles=sums,
            invalid_panel="formal-1",
            diagnostic_panel="repaired-diagnostic",
            accepted_panel="formal-2",
            verified_occurrences=final["counts"]["occurrences"],
        ),
    )


if __name__ == "__main__":
    main()
