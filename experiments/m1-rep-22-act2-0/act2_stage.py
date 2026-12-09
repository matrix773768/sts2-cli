"""Dispatch a supervised ACT2-0 stage."""
import os
from pathlib import Path
import sys

from act2_entry import POLICY, REPO, read, sha


def main():
    stage, *args = sys.argv[1:]
    policy = read(REPO / "experiments/m1-rep-21-perf-1/archive.json")["policy"]
    assert sha(POLICY) == policy
    output = Path(os.environ["ACT2_OUTPUT"])
    if stage == "build-profile":
        from act2_profile import build
        build(output, *args)
    elif stage.startswith("build"):
        from act2_build import build
        build(output,complete=stage=="build-complete")
    elif stage in ("pilot", "confirm"):
        from act2_play import dispatch
        dispatch(output, stage, *args)
    elif stage == "verification":
        from act2_validation import run
        run(output, *args)
    elif stage == "analysis":
        from act2_analysis import analyze
        analyze(output, *args)
    elif stage == "query":
        from act2_query import run
        run(output, *args)
    elif stage == "profile":
        from act2_profile import run
        run(output, *args)
    elif stage == "compatibility":
        from act2_compatibility import run
        run(output, *args)
    else:
        from act2_history import run
        run(output, *args)


if __name__ == "__main__":
    main()
