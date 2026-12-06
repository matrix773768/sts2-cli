"""Separate SEARCH-3 research state and immutable predecessor sources."""
from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("DrawProbability")))
from draw_paths import ASSET, BASE as SEARCH2, OUT as SEARCH21, PREVIOUS as SEARCH1, REPO
from draw_paths import open_pin, pin, read, save, sha

OUT = REPO / "experiments/m1-rep-13-search-3"
RAW = ASSET / "experiment-logs/rep13-search-3/first"
WEIGHTS = ASSET / "checkpoints/rep13-search-3/first"
CLOCK = read(OUT / "clock.json")
SCHEMA = "sts2.rep13.shared-joint.v1"
ARMS = ("F-Joint", "R2")
ROOMS = ("Ordinary", "Elite", "Boss")


def cutoff(name="safe"):
    return datetime.fromisoformat(CLOCK[name]).timestamp()
