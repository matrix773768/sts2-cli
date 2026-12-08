"""Isolated CHANCE-1 paths and deadlines."""
from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("ChanceStudy")))
from chance_paths import ASSET, OUT as PREVIOUS, RAW as PREVIOUS_RAW, BUILD as PREVIOUS_BUILD, open_pin, pin, read, save, sha

OUT = REPO / "experiments/m1-rep-18-chance-1"
RAW = ASSET / "experiment-logs/rep18-chance-1/first"
BUILD = ASSET / "engine-builds/rep18-chance-1"
CLOCK = read(OUT / "clock.json")
FRESH = (4021810000, 640)
ROOMS = ("Ordinary", "Elite", "Boss")
DOSES = (1, 2, 4, 8, 16, 32)


def cutoff(key):
    return datetime.fromisoformat(CLOCK[key]).timestamp()


def runtime_paths():
    import chance_runtime
    chance_runtime.RAW = RAW
    chance_runtime.configure()
