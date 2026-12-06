"""Immutable sources and scoped LOOP-0 outputs."""
from datetime import datetime
from pathlib import Path
import os
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name("GeneralReveal")))
from general_paths import ASSET,FAST,HARD,LEARN,OUT as SEARCH2,PREVIOUS as SEARCH1,REPO
from general_paths import open_pin,pin,read,save,sha

RUN=os.environ.get("LOOP0_RUN","first")
if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*",RUN) is None:
    raise ValueError("LOOP0_RUN must be a simple run name")
OUT=REPO/"experiments"/("m1-rep-14-loop-0" if RUN=="first" else f"m1-rep-14-loop-0-{RUN}")
RAW=ASSET/"experiment-logs/rep14-loop-0"/RUN
CLOCK=read(OUT/"clock.json")
ROOMS=("Ordinary","Elite","Boss")
BUDGETS=(32,64,96)


def cutoff(stage="safe"):
    return datetime.fromisoformat(CLOCK[stage]).timestamp()
