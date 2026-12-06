"""Supervise each stage in its own kill-on-close Windows Job."""
from datetime import datetime
import os
import sys

from large_paths import HERE, OUT, RAW, cutoff
import guard

if __name__ == "__main__":
    stage, *args = sys.argv[1:]
    limit = {"large_source": "production", "large_pilot": "safe",
             "large_cycle": "safe", "large_analysis": "safe", "large_failure": "safe"}[stage]
    os.environ["FAST1_DEADLINE"] = datetime.fromtimestamp(cutoff(limit)).astimezone().isoformat()
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(stage, args))
