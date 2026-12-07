"""Use the existing FAST-1 Windows Job supervisor with isolated output paths."""
import os
import sys

from capacity_paths import BUDGET, HERE, OUT, RAW, read
import guard

if __name__ == "__main__":
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    os.environ["FAST1_DEADLINE"] = read(BUDGET)["reap"]
    raise SystemExit(guard.supervise("pilot", sys.argv[1:]))
