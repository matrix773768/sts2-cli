"""Freeze the THROUGHPUT-6 candidate and supervise paired production."""
from argparse import ArgumentParser
from bisect import bisect_left
import subprocess
import sys

from tp6_config import HERE, ROOT, now, open_pin, pin, read, save
from summarize import load_rows


PLAN = {
    "holdout": [("holdout-p", "p", "holdout", 0, 0), ("holdout-x", "actor", "holdout", 0, 0)],
    "production": [("production-p-first", "p", "extension", 40, 0),
                   ("production-x-first", "actor", "extension", 40, 0),
                   ("production-x-last", "actor", "extension", 40, 0),
                   ("production-p-last", "p", "extension", 40, 0)],
    "capacity": [("capacity-p", "p", "extension", 72, 20), ("capacity-x", "actor", "extension", 72, 20)],
}
REVERSE = [("retest-x", "actor", "extension", 72, 20), ("retest-p", "p", "extension", 72, 20)]


def completed(name):
    folder = ROOT / name
    receipt, = (folder / "jobs").glob("*.json")
    job = read(receipt)
    assert not job["exit"] and not job["forced"] and job["active_after"] == 0, name
    result = read(folder / "result.json")
    rows = load_rows(folder)[0]
    assert result["completed"] == read(folder / "launch.json")["cases"] == len(rows) == len({r["id"] for r in rows})
    return result, rows


def compare(left, right):
    a, a_rows = completed(left)
    b, b_rows = completed(right)
    assert a["panel"] == b["panel"], (left, right)
    keys = ("digest", "short", "o96_roots")
    indexed = lambda rows: {r["id"]: tuple(r[k] for k in keys) for r in rows}
    a_states, b_states = indexed(a_rows), indexed(b_rows)
    if a_states != b_states:
        mismatch = next(i for i in a_states.keys() | b_states.keys() if a_states.get(i) != b_states.get(i))
        path = ROOT / f"first-difference-{left}-{right}.json"
        if not path.exists():
            save(path, dict(left=left, right=right, id=mismatch, expected=[r for r in a_rows if r["id"] == mismatch],
                            actual=[r for r in b_rows if r["id"] == mismatch]))
        raise RuntimeError(f"FULL difference on {path}")
    return pin(ROOT / right / "result.json")


def freeze(indexed, why):
    baseline = "p-profile"
    dev = ["o96-audit", "exact-shadow", "score-shadow", "screen-p-first", "screen-actor", "screen-rows",
           "screen-condition", "screen-p-last", "encode-p-first", "encode-x", "encode-p-last", "lifecycle-reference"]
    evidence = [compare(baseline, name) for name in dev]
    assert not (ROOT / "frozen-plan.json").exists()
    save(ROOT / "frozen-plan.json", dict(when=now().isoformat(), why=why, candidate=pin(ROOT/"native-v2"/"artifact.json"),
         modes=["p", "actor"], indexed=indexed, condition_reuse=False, dev=evidence, contract=PLAN))


def run(section):
    assert section in PLAN or section == "capacity-retest"
    frozen = read(ROOT / "frozen-plan.json")
    assert frozen["contract"] == {k: [list(x) for x in v] for k, v in PLAN.items()}
    open_pin(frozen["candidate"])
    if section != "holdout":
        holdout = read(ROOT / "holdout-audit-check-output" / "results.json")
        assert {r["job"]: r["cases"] for r in holdout["jobs"]} == {"holdout-p": 144, "holdout-x": 144}
    finished = []
    items = PLAN.get(section, REVERSE)
    if section == "capacity-retest":
        initial, rows = completed("capacity-x")
        phase = initial["phases"][0]
        start, end, width = phase["start"], phase["end"], 120*10**9
        done = sorted(row["end"] for row in rows)
        starts = [start, end-width, *(stamp+1 for stamp in done if start <= stamp < end-width)]
        minimum = min((bisect_left(done,t+width)-bisect_left(done,t))/120 for t in starts)
        assert end-start > width and 29 <= minimum <= 31
        path = ROOT/"capacity-retest-plan.json"
        if not path.exists():
            save(path, dict(when=now().isoformat(), primary_minimum_120s=minimum,
                 reason="Reverse order same workload after observing a borderline sustained-window result",
                 identity=pin(ROOT/"frozen-plan.json"), primary=pin(ROOT/"capacity-stage.json"), jobs=items))
    for name, mode, panel, menus, skip in items:
        args = [name, mode, panel]
        if menus:
            args += ["--menus", str(menus)]
        if skip:
            args += ["--skip", str(skip)]
        if mode == "actor" and frozen["indexed"]:
            args += ["--score-rows", "indexed"]
        if not (ROOT/name).exists():
            subprocess.run([sys.executable, "-B", str(HERE/"tp6_config.py"), *args], check=True)
        assert read(ROOT/name/"launch.json")["arguments"] == args
        completed(name)
        finished.append(name)
    for left, right in zip(finished[::2], finished[1::2], strict=True):
        compare(left, right)
    if section == "capacity-retest":
        compare("capacity-p", "retest-p")
        compare("capacity-x", "retest-x")
    path = ROOT / (section+"-stage.json")
    if not path.exists():
        save(path, dict(plan=pin(ROOT/"frozen-plan.json"), jobs=[pin(ROOT/name/"result.json") for name in finished]))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    select = sub.add_parser("freeze")
    select.add_argument("--indexed", action="store_true")
    select.add_argument("--why", required=True)
    execute = sub.add_parser("run")
    execute.add_argument("section", choices=(*PLAN, "capacity-retest"))
    args = cli.parse_args()
    if args.command == "freeze":
        freeze(args.indexed, args.why)
    else:
        run(args.section)
