"""Paths and absolute stops for the isolated CHANCE-0 study."""
from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("SearchAudit")))
from search_study import ASSET, OUT as SEARCH, open_pin, pin, read, save, sha

OUT = REPO / "experiments/m1-rep-18-chance-0"
RAW = ASSET / "experiment-logs/rep18-chance-0/first"
BUILD = ASSET / "engine-builds/rep18-chance-0"
CLOCK = read(OUT / "clock.json")


def cutoff(key):
    return datetime.fromisoformat(CLOCK[key]).timestamp()
