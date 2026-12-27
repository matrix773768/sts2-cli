"""Immutable local receipts. Full private files stay outside Git and the light zip."""

from env1 import *
from light import verify


def manifest(folder, ignore=()):
    ans = {}
    for f in sorted(folder.rglob("*")):
        if not f.is_file() or "__pycache__" in f.parts or f.name in ignore:
            continue
        assert f.resolve().is_relative_to(folder)
        h = hashlib.sha256()
        with f.open("rb") as stream:
            for b in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(b)
        ans[f.relative_to(folder).as_posix()] = [f.stat().st_size, h.hexdigest()]
    return ans


def upstream():
    files = [
        REPO / "configs/rep-battle-official.json",
        REPO / "engine/CombatValue/encode.py",
        REPO / "engine/CombatValue/train.py",
        REPO / "experiments/combat-solve-9/src/exact.rs",
        REPO / "experiments/combat-tail-lab/src/main.rs",
        REPO / "experiments/combat-solve-8/driver/src/main.rs",
        REPO / "experiments/combat-solve-8/driver/src/roll.rs",
        REPO / "docs/combat-solve-10/POOL.csv",
        REPO / "docs/combat-solve-10/WEIGHTS.txt",
        ASSET / read(REPO / "configs/rep-battle-official.json")["jb"]["path"],
    ]
    files.extend((REPO / "experiments/combat-solve-10/src").glob("*.rs"))
    files.extend((REPO / "engine/combat-math-engine/src").glob("*.rs"))
    files.extend(S10 / "admission" / f"{r}.json" for r in read(OUT / "verify1/panel/complete.json"))
    return {f.relative_to(REPO.parent).as_posix(): pin(f) for f in files}


def check():
    assert OUT.name == "run01"
    verify(DOC)
    for f, h in read(OUT / "verify1/frozen.json")["pins"].items():
        assert pin(REPO.parent / f) == h
    assert read(OUT / "verify1/clock-audit.json")["paired"] == 448
    assert read(OUT / "verify1/cold-audit.json")["public"]["checked"] == 11573
    assert read(OUT / "review/review.json")["moves"] == {
        k: 804 for k in ["eager", "snapshot", "full", "lazy"]
    }
    assert len(read(OUT / "data/menus.json")["sources"]) == 1925
    assert read(OUT / "constant1/frozen.json")["max_train_error"] == 0
    return dict(
        private=manifest(OUT, ["closed.json"]),
        source=manifest(HERE),
        docs=manifest(DOC, ["RECEIPT.json"]),
        upstream=upstream(),
    )


def main(op):
    assert op in ("seal", "verify")
    if op == "seal":
        guard()
    item = check()
    close = OUT / "closed.json"
    receipt = DOC / "RECEIPT.json"
    summary = dict(
        base="90cd075109bdf46c58313796c7d49db38fbcd02e",
        local=OUT.relative_to(REPO.parent).as_posix(),
        counts={k: len(v) for k, v in item.items()},
        private_bytes=sum(v[0] for v in item["private"].values()),
        frozen=pin(OUT / "verify1/frozen.json"),
        audit=read(OUT / "verify1/cold-audit.json"),
        rebuild=read(OUT / "review/review.json"),
    )
    if op == "seal":
        data = (json.dumps(item, sort_keys=True, indent=2) + "\n").encode()
        summary["manifest_sha256"] = sha(data)
        write(receipt, summary)
        write(close, data)
    else:
        summary["manifest_sha256"] = pin(close)
        assert item == read(close) and summary == read(receipt)
    print(op, summary["counts"], summary["private_bytes"], summary["manifest_sha256"])


if __name__ == "__main__":
    main(sys.argv[1])
