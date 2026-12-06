"""Run each experiment stage in a deadline-guarded Windows Job."""
from datetime import datetime
import os
import sys

from draw_paths import HERE, OUT, RAW, cutoff
import guard

if __name__ == "__main__":
    stage, *args = sys.argv[1:]
    if stage not in {"draw_sources", "draw_panel", "draw_gate", "draw_cache", "draw_fit",
                     "draw_eval", "draw_shadow", "draw_native_checks"}:
        raise SystemExit(stage)
    deadline = cutoff("panel_stop" if stage in {"draw_sources", "draw_panel"} else "safe")
    os.environ["FAST1_DEADLINE"] = datetime.fromtimestamp(deadline).astimezone().isoformat()
    guard.HERE, guard.OUT, guard.RAW = HERE, OUT, RAW
    raise SystemExit(guard.supervise(stage, args))
