"""Supervise every CHANCE-1 worker under the existing kill-on-close Windows Job."""
import os
import sys

from paths1 import CLOCK, HERE, OUT, RAW
import guard

if __name__ == "__main__":
    assert sys.argv[1] in {"historical1", "sources1", "build1", "batch1", "endpoints1", "live1", "pressure1", "random1"}
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    os.environ["FAST1_DEADLINE"] = CLOCK["hard"]
    raise SystemExit(guard.supervise(sys.argv[1], sys.argv[2:]))
