"""Rebuild read-only adapters after formatting and recheck the frozen policies."""

from build1 import compile_one
from study import *
from analyze import load


def check(d, dest):
    meta = read(d / "frozen.json")
    meta["build"] = dest.name
    for key in ["PC.bin", "CA.bin"]:
        write(dest / key, (d / key).read_bytes())
    for f in [dest / "PC.bin", dest / "CA.bin", *(dest / (m + ".exe") for m in MODES)]:
        meta["pins"][str(f.relative_to(REPO.parent))] = pin(f)
    write(dest / "frozen.json", meta)
    compile_one(dest, "boards", ["--test", HERE / "src/boards.rs", "-o", "tests.exe"])
    subprocess.run([dest / "tests.exe"], check=True)
    compile_one(dest, "cboard", [HERE / "src/boards.rs", "-o", "cboard.exe"])
    with (dest / "timing.txt").open("xb") as f:
        subprocess.run(
            [
                dest / "cboard.exe",
                dest / "CA.bin",
                OUT / "data/stem.bin",
                d / "boards64/boards.raw",
                dest / "fresh.out",
            ],
            stdout=f,
            check=True,
        )
    assert pin(dest / "fresh.out") == pin(d / "boards64/A.out")
    counts = {}
    for mode in MODES:
        cases = 0
        with Engine(dest, mode) as host:
            for rank, wire, rows in panel():
                expected = load(d / "panel" / (rank + ".gz"))
                for j, key in enumerate(("E0", "E1", "E2")):
                    result, plan, bills = host.price(wire, paths(rows), j, 2)
                    same(expected["arms"][key]["selected"], result)
                    assert (
                        sha(json.dumps([sorted(plan.items()), bills]).encode())
                        == expected["arms"][key]["proof"]
                    )
                    cases += len(rows)
        print(mode, cases, flush=True)
        counts[mode] = cases
    write(dest / "review.json", dict(moves=counts, binary=pin(dest / "fresh.out")))


if __name__ == "__main__":
    check(OUT / "verify1", OUT / sys.argv[1])
