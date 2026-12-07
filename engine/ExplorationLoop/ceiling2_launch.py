"""CEILING-2 isolated production, supervised through a deadline Windows Job."""
import os
import sys

os.environ.update(CEILING2_RUN="1", CEILING03_PLATING="1")

import guard
from ceiling02_paths import CLOCK, HERE, OUT, RAW


if __name__ == "__main__":
    module, *args = sys.argv[1:]
    if module not in {"ceiling2_source", "ceiling2_inverse", "ceiling2_pair", "ceiling2_study", "ceiling2_rules", "ceiling2_resources",
                      "ceiling2_solo", "ceiling2_controls",
                      "ceiling02_build", "ceiling02_rules"}:
        raise ValueError(module)
    os.environ["FAST1_DEADLINE"] = CLOCK["run"]
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(module, args))
