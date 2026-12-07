"""Execute a research probe under a Windows Job deadline."""
import os
import sys

import guard
from ceiling02_paths import CLOCK, HERE, OUT, RAW


if __name__ == "__main__":
    module, *args = sys.argv[1:]
    if module not in {"ceiling02_build", "ceiling02_produce", "ceiling02_pair", "ceiling02_rules"}:
        raise ValueError(module)
    os.environ["FAST1_DEADLINE"] = CLOCK["run"]
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(module, args))
