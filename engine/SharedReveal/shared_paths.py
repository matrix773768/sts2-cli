"""Isolated REP-13-SEARCH-1 paths and frozen predecessor identities."""
from datetime import datetime
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE.with_name("SearchAudit")))
from search_study import ASSET, FAST, HARD, LEARN, PINS, REPO, open_pin, pin, pinned, read, save, sha

PREV=REPO/"experiments/m1-rep-13-search-0"
OUT=REPO/"experiments/m1-rep-13-search-1"
RAW=ASSET/"experiment-logs/rep13-search-1/first"
BUILD=ASSET/"engine-builds/rep13-search-1"
WEIGHTS=ASSET/"checkpoints/rep13-search-1"
CLOCK=read(OUT/"clock.json")
ROOMS=("Elite","Boss")
DEVELOP=(4261300000,768)
FORMAT="sts2.rep13.public-action.v1"

def cutoff(which="safe"):
    return datetime.fromisoformat(CLOCK[which]).timestamp()
