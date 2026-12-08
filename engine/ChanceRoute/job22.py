"""All workloads use the same kill-on-close hard stop."""
import os
import sys

from paths22 import BOOT, CLOCK, HERE, RAW_BOOT, RAW_ROUTE, ROUTE
import guard

if __name__ == "__main__":
    area, module, *args = sys.argv[1:]
    assert area in ("route", "bootstrap") and module in ("build22", "act22", "bootstrap22", "safety22")
    guard.HERE = HERE
    guard.OUT, guard.RAW = (ROUTE, RAW_ROUTE) if area == "route" else (BOOT, RAW_BOOT)
    os.environ["FAST1_DEADLINE"] = CLOCK["hard"]
    raise SystemExit(guard.supervise(module, args))
