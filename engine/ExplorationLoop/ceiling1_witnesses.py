"""Recover already collected O96 candidate witnesses from frozen JSON source tapes."""
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter, time_ns

from ceiling01_capture import dependencies
from ceiling02_pair import run_tape, summarize
from ceiling02_paths import OUT, RAW, checked, digest, pin, read, save


def main():
    dependencies()
    panel = read(OUT / "panel.json")
    verified = {r["id"] for r in read(OUT / "outcome-index.json") if r["paired"]}
    entries = read(checked(panel["entries"])[0])
    sources = {r["source"]: r["tape"] for r in read(OUT / "production.json")["source_worlds"]}
    cases = {}
    for entry in entries:
        if entry["id"] not in verified or entry["encounter"] in cases:
            continue
        source = sources[entry["seed"]]
        row = read(checked(source)[0])
        assert row["seed"] == entry["seed"]
        world = row["world"]
        tape = world["tape"]
        at = entry["entry"]
        assert tape[:at] == entry["original_tape"] and tape[at:at+len(entry["jb_tape"])] == entry["jb_tape"]
        branch = world["branch_samples"].get(str(at))
        terminal = world["terminal_samples"].get(str(at))
        if branch:
            cases[entry["encounter"]] = (entry, branch, terminal, tape, source)
    root = RAW / "formal-witnesses" / str(time_ns())
    root.mkdir(parents=True)
    tasks = []
    for entry, branch, terminal, tape, source in cases.values():
        for kind, candidate in (("c", branch), ("terminal", terminal)):
            if candidate is None:
                continue
            assert entry["entry"] <= candidate["step"] < entry["entry"] + len(entry["jb_tape"])
            assert 0 < candidate["transition_count"] <= 96
            for i in range(len(candidate["actions"])):
                current = dict(entry, branch=candidate, branch_prefix=tape[:candidate["step"]])
                tasks.append((kind, i, current, source))

    plan = root / "plan.private.json.gz"
    save(plan, [{"id": e["id"], "kind": kind, "i": i, "source_tape": source, "plan": e["branch"]}
                for kind, i, e, source in tasks])
    start = perf_counter()

    def run(item):
        kind, i, entry, source = item
        mode = f"branch{i}"
        label = mode + ("-terminal" if kind == "terminal" else "")
        folder = root / entry["id"] / label
        result = run_tape(entry, folder, mode)
        status = (result.get("c_proof") or {}).get("status")
        record = {"id": entry["id"], "encounter": entry["encounter"], "mode": label,
                  "certified": result["status"] == "branch_replayed" and status in {"c_fields_match", "terminal_match"},
                  "result": summarize(result), "assets": [pin(p) for p in folder.iterdir() if p.is_file()],
                  "source_tape": source, "candidate_sha256": digest(entry["branch"]["ends"][i])}
        print(kind, entry["encounter"], mode, status, record["certified"], flush=True)
        return record

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, tasks))
    save(OUT / "branches-formal-restored.json", {"entries": panel["entries"], "source_plan": pin(plan),
        "requested": len(tasks), "wall_s": perf_counter() - start, "results": results})


if __name__ == "__main__":
    main()
