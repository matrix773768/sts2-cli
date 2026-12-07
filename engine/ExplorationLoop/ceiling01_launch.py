"""Run engineering probes in deadline-bound Windows Job Objects."""
import os
import sys

import guard
from ceiling01_paths import CLOCK, HERE, OUT, RAW


if __name__ == "__main__":
    module, *args = sys.argv[1:]
    if module not in {"ceiling01_native", "ceiling01_host", "ceiling01_capture", "ceiling01_solver",
                      "ceiling01_public", "ceiling01_hk_replay"}:
        raise ValueError(module)
    os.environ["FAST1_DEADLINE"] = CLOCK["run"]
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(module, args))
