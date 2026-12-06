"""Launch each research stage under the established Windows Job guard."""
from datetime import datetime
import os
import sys

from search_study import HERE, OUT, RAW, cutoff
import guard

if __name__ == "__main__":
    stage, *args = sys.argv[1:]
    if stage not in {"build", "search_census", "estimate", "pilot_check"}:
        raise SystemExit(stage)
    os.environ["FAST1_DEADLINE"] = datetime.fromtimestamp(cutoff()).astimezone().isoformat()
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(stage, args))
