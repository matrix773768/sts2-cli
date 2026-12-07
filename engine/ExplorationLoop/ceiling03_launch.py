"""Launch the 0.3 study in a separate, deadline-supervised Windows Job."""
import os
import sys

os.environ["CEILING03_RUN"] = "1"

import guard
from ceiling02_paths import CLOCK, HERE, OUT, RAW


if __name__ == "__main__":
    module, *args = sys.argv[1:]
    if module not in {"ceiling02_build", "ceiling02_pair", "ceiling02_rules", "ceiling03_run", "ceiling03_bench", "ceiling03_barrier",
                      "ceiling03_fresh", "ceiling03_native"}:
        raise ValueError(module)
    os.environ["FAST1_DEADLINE"] = CLOCK["run"]
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(module, args))
