"""Run CEILING-1 workers under the absolute Windows Job deadline."""
import os
import sys

os.environ.update(CEILING1_RUN="1", CEILING03_PLATING="1")

import guard
from ceiling02_paths import CLOCK, HERE, OUT, RAW


if __name__ == "__main__":
    module, *args = sys.argv[1:]
    if module not in {"ceiling1_panel", "ceiling1_eval", "ceiling1_witnesses", "ceiling02_build", "ceiling02_rules",
                      "ceiling03_barrier"}:
        raise ValueError(module)
    os.environ["FAST1_DEADLINE"] = CLOCK["run"]
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(module, args))
