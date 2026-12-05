"""Run a study stage in the existing Windows Job and the absolute deadline."""
from datetime import datetime
import os
import sys

from prod_paths import HERE, OUT, RAW, cutoff
import guard

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in {"build", "prepare", "produce", "archive", "source_check", "audit_data"}:
        raise SystemExit("stage must be build, prepare, produce, source_pool or archive")
    os.environ["FAST1_DEADLINE"] = datetime.fromtimestamp(cutoff("deadline")).astimezone().isoformat()
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(sys.argv[1], sys.argv[2:]))
