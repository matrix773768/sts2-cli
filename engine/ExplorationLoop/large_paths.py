"""Scoped assets and an absolute clock for REP-14-LOOP-2-LARGE."""
from datetime import datetime
import os
import re

from loop1_paths import ASSET, HERE, LOOP0, LEARN, REPO, ROOMS, open_pin, pin, read, save, sha

RUN = os.environ.get("LOOP_LARGE_RUN", "first")
if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", RUN):
    raise ValueError("Use a simple reproduction ID")
LOOP1 = REPO / "experiments/m1-rep-14-loop-1"
OUT = REPO / "experiments" / ("m1-rep-14-loop-2-large" if RUN == "first" else f"m1-rep-14-loop-2-large-{RUN}")
RAW = ASSET / "experiment-logs/rep14-loop-2-large" / RUN
WEIGHTS = ASSET / "checkpoints/rep14-loop-2-large" / RUN
CLOCK = read(OUT / "clock.json")
ARM = "K16-LARGE"
DRAWS = 8
GEN_BUDGET, ROLL_BUDGET, EVAL_BUDGET = 96, 32, 96
FRESH_START, FRESH_CAP = 4254800000, 32768

def cutoff(stage):
    return datetime.fromisoformat(CLOCK[stage]).timestamp()
