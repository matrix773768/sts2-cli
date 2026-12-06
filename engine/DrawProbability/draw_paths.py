"""SEARCH-2.1 output paths; SEARCH-2 inputs remain read-only."""
from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("GeneralReveal")))
from general_paths import ASSET, OUT as BASE, PREVIOUS, REPO, open_pin, pin, read, save, sha

OUT = REPO / "experiments/m1-rep-13-search-2.1"
RAW = ASSET / "experiment-logs/rep13-search-2.1/first"
WEIGHTS = ASSET / "checkpoints/rep13-search-2.1/first"
CLOCK = read(OUT / "clock.json")
SCHEMA = "sts2.rep13.draw-probability.v1"


def cutoff(stage="safe"):
    return datetime.fromisoformat(CLOCK[stage]).timestamp()
