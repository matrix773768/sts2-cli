"""Run study workers inside the frozen kill-on-close Windows supervisor."""
import os
import sys

from paths2 import CLOCK, HERE, OUT, RAW
import guard

if __name__ == "__main__":
    assert sys.argv[1] in {"sources2", "study2", "build2", "live2", "late2"}
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    os.environ["FAST1_DEADLINE"] = CLOCK["hard"]
    raise SystemExit(guard.supervise(sys.argv[1], sys.argv[2:]))
