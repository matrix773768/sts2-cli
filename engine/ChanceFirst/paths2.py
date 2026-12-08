"""Private paths and clock for the first-action study."""
from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("ChanceNext")))
from paths1 import ASSET, OUT as PREVIOUS, open_pin, pin, read, save, sha

OUT = REPO / "experiments/m1-rep-18-chance-2"
RAW = ASSET / "experiment-logs/rep18-chance-2/first"
BUILD = ASSET / "engine-builds/rep18-chance-2"
CLOCK = read(OUT / "clock.json")
DOMAINS = {
    "dev": (4021820000, 2048),
    "ind": (4021830000, 3072),
    "census": (4021840000, 128),
    "live": (4021850000, 768),
    "factor": (4021860000, 768),
    "late": (4021870000, 128),
}
TARGETS = {
    "dev": {"Ordinary": 32, "Elite": 48, "Boss": 48},
    "ind": {"Ordinary": 64, "Elite": 96, "Boss": 96},
}
ROOMS = ("Ordinary", "Elite", "Boss")


def cutoff(key):
    return datetime.fromisoformat(CLOCK[key]).timestamp()


def configure():
    import chance_runtime
    chance_runtime.RAW = RAW
    chance_runtime.configure()
