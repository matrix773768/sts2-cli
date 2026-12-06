"""Isolated SEARCH-2 paths and frozen SEARCH-1 native assets."""
from datetime import datetime
import os
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE.with_name("SharedReveal")))
from shared_paths import ASSET, FAST, HARD, LEARN, PINS, REPO, open_pin, pin, pinned, read, save, sha
from shared_paths import OUT as PREVIOUS

EXPERIMENT="m1-rep-13-search-2"
RUN=os.environ.get("SEARCH2_RUN","first")
if re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*",RUN) is None:
    raise ValueError("SEARCH2_RUN must be a simple run name")
OUT=REPO/"experiments"/(EXPERIMENT if RUN=="first" else f"{EXPERIMENT}-{RUN}")
RAW=ASSET/"experiment-logs/rep13-search-2"/RUN
WEIGHTS=ASSET/"checkpoints/rep13-search-2"
if RUN!="first":WEIGHTS=WEIGHTS/RUN
CLOCK=read(OUT/"clock.json")
FORMAT="sts2.rep13.general-reveal.v1"
ROOMS=("Ordinary","Elite","Boss")
DEVELOP=(4261400000,1280)

def cutoff(kind="safe"):
    return datetime.fromisoformat(CLOCK[kind]).timestamp()

def room(name):
    return name if name in ("Elite","Boss") else "Ordinary"
