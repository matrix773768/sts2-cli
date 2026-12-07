"""Run ordered fixed-panel recovery, preserving every completed root immediately."""
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import sys
from time import perf_counter, time_ns

from ceiling01_capture import dependencies
from ceiling02_pair import verify_entry
from ceiling02_paths import OUT, RAW, artifact, checked, pin, read, save


def run(cohort, only):
    dependencies()
    plan = read(OUT / "pilot-plan.json")
    previous = artifact("production.json")
    assert previous["selected"] == plan["upstream"]
    source = read(checked(plan["upstream"])[0])
    by_id = {entry["id"]: entry for entry in source}
    groups = {"blocked": plan["phase1"], "regression": plan["phase2"], "fixed": plan["phase1"] + plan["phase2"]}
    selected = [by_id[entry] for entry in groups[cohort] if not only or by_id[entry]["encounter"] in only]
    assert selected
    start = perf_counter()
    dest = RAW / "paired" / f"{cohort}-{time_ns()}"
    dest.mkdir(parents=True)
    save(dest / "plan.json", {"cohort": cohort, "requested": [entry["id"] for entry in selected], "first": plan["upstream"]})
    with ThreadPoolExecutor(4) as pool:
        records = list(pool.map(partial(verify_entry, batch=dest), selected))
    index = {"cohort": cohort, "requested": len(selected), "confirmed": sum(row["independent_paired"] for row in records),
             "plan": pin(dest / "plan.json"), "first": plan["upstream"], "wall_s": perf_counter() - start,
             "results": records}
    save(dest / "summary.json", index)
    name = f"pair-{cohort}" if not only else f"target-{cohort}-{len(selected)}"
    save(OUT / f"{name}.json", {**index, "receipt": pin(dest / "summary.json")})


if __name__ == "__main__":
    run(sys.argv[1], set(sys.argv[2:]))
