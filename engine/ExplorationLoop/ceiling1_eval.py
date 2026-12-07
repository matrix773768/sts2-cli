"""Execute fixed panels with per-attempt archival and separate engineering lanes."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import partial
from time import perf_counter, time_ns
import sys

from ceiling01_capture import dependencies
from ceiling02_pair import run_tape, summarize, verify_entry
from ceiling02_paths import CEILING0, CEILING03, CLOCK, OUT, RAW, REPO, artifact, checked, digest, pin, read, save


def run_set(entries, directory, workers):
    start = perf_counter()
    directory.mkdir(parents=True)
    with ThreadPoolExecutor(workers) as pool:
        records = list(pool.map(partial(verify_entry, batch=directory), entries))
    return {"requested": len(entries), "confirmed": sum(r["independent_paired"] for r in records),
            "workers": workers, "wall_s": perf_counter() - start, "results": records}


def development():
    dependencies()
    basis = read(CEILING03 / "pair-fresh.json")
    entries = read(checked(read(CEILING03 / "fresh-production.json")["selected"])[0])
    failed = {r["id"] for r in basis["results"] if not r["independent_paired"]}
    cases = [r for r in entries if r["id"] in failed]
    assert len(cases) == len(failed) == 5
    name = "repair-" + str(time_ns())
    result = run_set(cases, RAW / "engineering" / name, 4)
    save(OUT / (name + ".json"), result)


def throughput():
    dependencies()
    basis = read(CEILING03 / "pair-fresh.json")
    entries = read(checked(read(CEILING03 / "fresh-production.json")["selected"])[0])
    accepted = {r["id"] for r in basis["results"] if r["independent_paired"]}
    cases = {}
    for entry in entries:
        if entry["id"] in accepted:
            cases.setdefault(entry["encounter"], entry)
    assert len(cases) == 6
    ordered = list(cases.values())
    folder = RAW / "throughput" / str(time_ns())
    result = [run_set(seq, folder / str(workers), workers) for seq, workers in ((ordered, 3), (ordered[::-1], 6))]
    for row in result:
        row["attempts_per_min"] = 60 * row["requested"] / row["wall_s"]
        row["verified_per_min"] = 60 * row["confirmed"] / row["wall_s"]
    save(OUT / "throughput.json", {"cases": [x["id"] for x in ordered], "results": result})


def preflight(which="all"):
    dependencies()
    panel = read(OUT / "panel.json")
    cases = read(checked(panel["entries"])[0])
    assert [case["id"] for case in cases] == [row["id"] for row in panel["formal"]]
    if which == "failed":
        previous = sorted(OUT.glob("preflight-*.json"))
        states = {r["id"]: r["attempt"]["status"] for file in previous for r in read(file)["results"]}
        cases = [case for case in cases if states.get(case["id"]) not in ("native_win", "native_death")]
    elif which != "all":
        raise ValueError(which)
    folder = RAW / "preflight" / str(time_ns())
    def jb_only(entry):
        dest = folder / entry["id"]
        result = run_tape(entry, dest, "jb")
        print(entry["id"][:10], entry["encounter"], result["status"], flush=True)
        return {"id": entry["id"], "encounter": entry["encounter"], "attempt": summarize(result),
                "assets": [pin(p) for p in dest.iterdir() if p.is_file()]}
    start = perf_counter()
    with ThreadPoolExecutor(8) as pool:
        rows = list(pool.map(jb_only, cases))
    save(OUT / ("preflight-" + folder.name + ".json"), {"panel_sha256": digest(panel),
        "wall_s": perf_counter() - start, "results": rows})


def branches(scope):
    dependencies()
    if scope == "fixed":
        locked = read(CEILING03 / "pilot-plan.json")["upstream"]
        entries = {entry["id"]: entry for entry in read(checked(locked)[0])}
        old = [row for name in ("branches-plating.json", "branches-extra-plating.json")
               for row in read(CEILING03 / name)["records"]]
        assert len(old) == 20
        jobs = [(entries[row["id"]], f'branch{row["number"]}') for row in old]
    else:
        locked = read(OUT / "panel.json")["entries"]
        formal = read(checked(locked)[0])
        accepted = {r["id"] for f in OUT.glob("cohort-*.json")
                    for r in read(f)["results"] if r["independent_paired"]}
        cases = {}
        for entry in formal:
            if entry["id"] in accepted and entry["branch"]:
                cases.setdefault(entry["encounter"], entry)
        entries = list(cases.values())
        jobs = [(entry, f"branch{i}") for entry in entries for i in range(len(entry["branch"]["actions"]))]
    folder = RAW / "branch-proof" / scope / str(time_ns())

    def verify(task):
        entry, mode = task
        dest = folder / entry["id"] / mode
        row = run_tape(entry, dest, mode)
        return {"id": entry["id"], "encounter": entry["encounter"], "mode": mode,
                "certified": (row.get("c_proof") or {}).get("status") in {"c_fields_match", "terminal_match"},
                "result": summarize(row), "assets": [pin(p) for p in dest.iterdir() if p.is_file()]}

    if scope == "formal":
        jobs.extend((dict(entry, branch=entry["terminal_branch"], branch_prefix=entry["terminal_prefix"]), "branch0-terminal")
                    for entry in entries if entry.get("terminal_branch"))
    # Separate C and terminal runs so a path cannot overwrite another proof.
    with ThreadPoolExecutor(4) as pool:
        result = list(pool.map(verify, [item for item in jobs if item[1] != "branch0-terminal"]))
    if scope == "formal":
        for entry, label in jobs:
            if label != "branch0-terminal":
                continue
            dest = folder / entry["id"] / label
            row = run_tape(entry, dest, "branch0")
            result.append({"id": entry["id"], "encounter": entry["encounter"], "mode": label,
                           "certified": (row.get("c_proof") or {}).get("status") == "terminal_match",
                           "result": summarize(row), "assets": [pin(p) for p in dest.iterdir() if p.is_file()]})
    save(OUT / f"branches-{scope}.json", {"entries": locked, "requested": len(jobs), "results": result})


def freeze_execution():
    panel = read(OUT / "panel.json")
    pilot = read(OUT / "throughput.json")
    fastest = max(pilot["results"], key=lambda r: r["attempts_per_min"])
    repair = max(OUT.glob("repair-*.json"), key=lambda p: p.name)
    fixed = read(OUT / "branches-fixed.json")
    assert read(repair)["confirmed"] == 5
    assert fixed["requested"] == sum(r["certified"] for r in fixed["results"]) == 20
    assert read(OUT / "random-barriers.json")["verified"] == 3
    assert read(OUT / "leakage.json")["exit"] == 0
    path = OUT / "execution-plan.json"
    if path.exists():
        raise FileExistsError(path)
    def file_sha(file):
        import hashlib
        return hashlib.sha256(file.read_bytes()).hexdigest()
    sources = ("ceiling1_bindings.py", "ceiling1_eval.py", "ceiling02_binding.py", "ceiling02_pair.py",
               "ceiling02_paths.py", "ceiling03_prefix.py", "ceiling03_rewards.py", "ceiling0_sn_probe.py")
    save(path, {"frozen_at": datetime.now().astimezone().isoformat(), "panel_sha256": digest(panel),
                "throughput_sha256": digest(pilot), "repair_receipt": repair.name,
                "workers": fastest["workers"], "engineering": {
                    "repair_verified": read(repair)["confirmed"], "original_fixed_and_extra": fixed["requested"]},
                "source_sha256": {file: file_sha(REPO / "engine/ExplorationLoop" / file) for file in sources},
                "collector": artifact("build-collector-plating.json")["binary"],
                "auditor": artifact("build-auditor-plating.json")["binary"],
                "official": artifact("build-official.json"), "c_host": artifact("build-c-host.json")["binary"],
                "sn_ema": read(CEILING0 / "weights-v2.2.json"),
                "official_observer_vendor": read(CEILING0 / "dependency-sources.json"),
                "cohort_ids": list(dict.fromkeys(row["cohort"] for row in panel["formal"])),
                "stop": "Start a complete cohort only if fixed pilot s/attempt times cohort size times 1.75 plus 180 s fit before worker cutoff. Keep all attempted roots and never promote reserves in response to a failure.",
                "pilot_s_per_attempt": fastest["wall_s"] / fastest["requested"],
                "worker_cutoff": CLOCK["run"]})


def evaluate():
    dependencies()
    panel = read(OUT / "panel.json")
    plan = read(OUT / "execution-plan.json")
    assert digest(panel) == plan["panel_sha256"]
    import hashlib
    for filename, fingerprint in plan["source_sha256"].items():
        assert hashlib.sha256((REPO / "engine/ExplorationLoop" / filename).read_bytes()).hexdigest() == fingerprint
    assert artifact("build-collector-plating.json")["binary"] == plan["collector"]
    assert artifact("build-auditor-plating.json")["binary"] == plan["auditor"]
    assert artifact("build-official.json") == plan["official"]
    assert read(CEILING0 / "weights-v2.2.json") == plan["sn_ema"]
    checked(plan["sn_ema"])
    entries = read(checked(panel["entries"])[0])
    assert [r["id"] for r in entries] == [r["id"] for r in panel["formal"]]
    stop = datetime.fromisoformat(plan["worker_cutoff"])
    for cohort in plan["cohort_ids"]:
        cases = [r for r in entries if r["cohort"] == cohort]
        receipt = OUT / f"cohort-{cohort:02}.json"
        if receipt.is_file():
            continue
        remaining = (stop - datetime.now().astimezone()).total_seconds()
        required = plan["pilot_s_per_attempt"] * len(cases) * 1.75 + 180
        if remaining < required:
            save(OUT / "stop.json", {"reason": "frozen cost/time stop", "first_unstarted": cohort,
                                    "remaining_s": remaining, "required_s": required})
            break
        directory = RAW / "formal" / f"cohort-{cohort:02}-{time_ns()}"
        directory.mkdir(parents=True)
        save(OUT / f"launch-{cohort:02}.json", {"ids": [r["id"] for r in cases], "directory": directory.relative_to(RAW).as_posix(),
                   "started_at": datetime.now().astimezone().isoformat(), "remaining_s": remaining, "required_s": required})
        # The cohort folder is created before workers and every completed entry commits its own receipt.
        start = perf_counter()
        with ThreadPoolExecutor(plan["workers"]) as pool:
            records = list(pool.map(partial(verify_entry, batch=directory), cases))
        save(receipt, {"cohort": cohort, "wall_s": perf_counter() - start, "workers": plan["workers"],
                       "directory": directory.relative_to(RAW).as_posix(), "results": records})
        print("closed cohort", cohort, "from", len(cases), flush=True)


if __name__ == "__main__":
    argument, *extra = sys.argv[1:]
    operations = {"repair": development, "throughput": throughput, "preflight": preflight, "branches": branches,
                  "freeze": freeze_execution, "evaluate": evaluate}
    operations[argument](*extra)
