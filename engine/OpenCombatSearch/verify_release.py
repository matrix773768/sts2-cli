"""Verify release digests, comparisons and report links from the checked-in indices."""

from runner import *
import re, hashlib


def main():
    manifest = read(OUT / "archive.json")
    index_path = OUT / manifest["external_index"]["path"]
    assert assets.sha(index_path) == manifest["external_index"]["sha256"]
    grouped = read(index_path)
    frozen = read(OUT / "frozen-data-index.json.gz")
    by = {}
    for entries in [*grouped.values(), *(g["shards"] for g in frozen.values())]:
        for e in entries:
            if e["path"] in by:
                assert by[e["path"]] == e
            by[e["path"]] = e
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for _ in pool.map(assets.verify, by.values()):
            pass
    for name, digest in manifest["source_hashes"].items():
        assert assets.sha(REPO / name) == digest
    receipt = read(OUT / "formal-2-replay.json")
    scores = read(OUT / "formal-2-ranking.json")
    cov = read(OUT / "formal-2-coverage.json")
    assert scores["max_rebatch_drift"] < 0.001
    deploy = read(OUT / "deployment-parity.json")["matched"]
    for arm in "BCDE":
        c = cov[arm]["all"]["counts"]
        assert c["queries"] == deploy[arm]["menus"] and c["candidates"] == deploy[arm]["options"]
        if arm in "CE":
            assert c["native_legal"] == c["native_admitted"] and c["native_invalid"] == 0
    assert sum(d.get("options", 0) for d in deploy.values()) == receipt["counts"]["occurrences"]
    assert manifest["elapsed_minutes"] <= 90
    report = REPO / "docs/m1-rep-12a1-results.md"
    body = report.read_text(encoding="utf8")
    links = re.findall(r"\]\(([^)]+)\)", body)
    for rel in links:
        assert (report.parent / rel).resolve().exists(), rel
    worldsets = {s: {w["world"] for f in (DATA / s).glob("*.gz") for w in read(f)} for s in SPLITS}
    assert len(set.union(*worldsets.values())) == sum(map(len, worldsets.values()))
    assert all(len(v) == SPLITS[name][1] for name, v in worldsets.items())
    assert all(min(x) > frozen["dev"]["last_inclusive"][0] for x in worldsets.values())
    write(
        OUT / "verification.json",
        dict(
            unique_external_files=len(by),
            bytes=sum(v["size"] for v in by.values()),
            sha256_verified=True,
            source_code_hashes_verified=True,
            markdown_links=len(links),
            world_counts={s: len(v) for s, v in worldsets.items()},
            max_score_drift=scores["max_rebatch_drift"],
            all_official_options_accounted=receipt["counts"]["occurrences"],
            disjoint_source_worlds=True,
            default_open_legality=True,
        ),
    )


if __name__ == "__main__":
    main()
