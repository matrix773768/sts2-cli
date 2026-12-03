"""Rebuild verification for the formatted native source and default-open job contract."""

from runner import *
import subprocess, hashlib


def main():
    rebuilt = assets.resolve("engine-builds/rep12a1-reproduction-v1/target/release/rep12a1.exe")
    shipped = assets.resolve("engine-builds/rep12a1-default-v1/target/release/rep12a1_default.exe")
    tool = next((REPO.parent / "infra3a-tools/build-rustup/toolchains").glob("*/bin/rustfmt.exe"))

    def normalized(binary):
        p = binary.parents[2] / "engine/src/bin/collect.rs"
        raw = subprocess.run(
            [str(tool), "--emit", "stdout", "--edition", "2021"],
            input=p.read_bytes(),
            capture_output=True,
            check=True,
        ).stdout.replace(b"\r\n", b"\n")
        return hashlib.sha256(raw.strip()).hexdigest()

    digests = [normalized(b) for b in (shipped, rebuilt)]
    assert digests[0] == digests[1], digests
    roots_ = roots("dev", 64)
    score = Score()

    def audit(path):
        i = int(path.name.split(".")[0])
        rows = read(path)["rows"]
        jobs = [dict(j, search=True) for j, _ in roots_[4 * i : 4 * i + 4]]
        selections = iter(
            [m.get("chosen", m.get("score_only")) for r in rows for m in r["menus"] if "w" in m]
        )
        worlds = native.simulate(jobs, None, exe=rebuilt, extra=lambda q: next(selections))
        count = collections.Counter()
        for r, w in zip(rows, worlds):
            (f,) = w["settled"]
            assert r["actions"] == f["actions"] and r["hp"] == f["hp"]
            ms = w["search_log"]
            assert len(ms) == len(r["menus"])
            for m, n in zip(ms, r["menus"]):
                assert m["stats"] == n["stats"] and m.get("prefixes") == n.get("prefixes")
                assert [(o["actions"], o["end"]) for o in m["options"]] == [
                    (o["actions"], r["states"][o["state"]]) for o in n["options"]
                ]
                count.update(menus=1, options=m["count"])
            count.update(fights=1)
        return count

    totals = collections.Counter()
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for t in pool.map(audit, sorted((LOG / "dev-corrected" / "C").glob("*.gz"))):
            totals.update(t)
    write(
        OUT / "reproduction.json",
        dict(
            rebuilt=assets.entry(rebuilt),
            shipped=assets.entry(shipped),
            rustfmt_collector_sha256=digests[0],
            counts=dict(totals),
        ),
    )


if __name__ == "__main__":
    main()
