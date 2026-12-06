"""Separate namespaces and absolute clocks for the fixed-experience dose study."""
from datetime import datetime
import os
import re

from loop1_paths import ASSET,HERE,LOOP0,REPO,open_pin,pin,read,save,sha

RUN=os.environ.get("LOOP_DOSE_RUN","first")
if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*",RUN):
    raise ValueError("Invalid dose reproduction ID")
LOOP1=REPO/"experiments/m1-rep-14-loop-1"
OUT=REPO/"experiments"/("m1-rep-14-loop-1.1" if RUN=="first" else f"m1-rep-14-loop-1.1-{RUN}")
RAW=ASSET/"experiment-logs/rep14-loop-1.1"/RUN
WEIGHTS=ASSET/"checkpoints/rep14-loop-1.1"/RUN
CLOCK=read(OUT/"clock.json")
DOSES={"E16":16,"E64":64}


def cutoff(which="safe"):
    return datetime.fromisoformat(CLOCK[which]).timestamp()
