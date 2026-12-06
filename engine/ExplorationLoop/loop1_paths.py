"""The LOOP-1 assets use their own clock, weights and ledgers."""
from datetime import datetime
import os
import re

from loop_paths import ASSET, HERE, LEARN, OUT as LOOP0, REPO, ROOMS, open_pin, pin, read, save, sha

RUN=os.environ.get("LOOP1_RUN","first")
if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*",RUN) is None:
    raise ValueError("LOOP1_RUN must be a simple run name")
OUT=REPO/"experiments"/("m1-rep-14-loop-1" if RUN=="first" else f"m1-rep-14-loop-1-{RUN}")
RAW=ASSET/"experiment-logs/rep14-loop-1"/RUN
WEIGHTS=ASSET/"checkpoints/rep14-loop-1"/RUN
CLOCK=read(OUT/"clock.json")
EXTENSION_PATH=OUT/"clock-extension.json"
EXTENDED=os.environ.get("LOOP1_EXTEND")=="1"
EXTENSION=read(EXTENSION_PATH) if EXTENDED else None
if EXTENSION:
    CLOCK.update({key:EXTENSION[key] for key in ("production","training","evaluation","safe","deadline")})
ARMS={"FIX":32,"LOOP-L":32,"LOOP-H":96}
FRESH_FIRST=4254700000
FRESH_SIZE=2048
LANES=12


def cutoff(stage="safe"):
    return datetime.fromisoformat(CLOCK[stage]).timestamp()
