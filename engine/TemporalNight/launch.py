"""Enforce both the common absolute deadline and the stage's Windows Job cutoff."""
from datetime import datetime
import os
import sys

from night_paths import HERE, OUT, RAW, cutoff
import guard

if __name__ == "__main__":
    phase, module, *args = sys.argv[1:]
    limit = min(cutoff(), cutoff({"value": "value", "run": "archive", "final": "deadline"}[phase]))
    os.environ["FAST1_DEADLINE"] = datetime.fromtimestamp(limit).astimezone().isoformat()
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(module, args))
