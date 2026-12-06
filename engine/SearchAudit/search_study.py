"""Paths and immutable assets for the separate REP-13 search diagnostic."""
from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
for part in ("TemporalLearn", "TemporalProduction", "InfraFast1", "RelativeValue"):
    sys.path.append(str(HERE.with_name(part)))
from study_paths import ASSET, FAST, HARD, LEARN, PINS, pinned, read, save, sha

OUT = REPO / "experiments/m1-rep-13-search-0"
RAW = ASSET / "experiment-logs/rep13-search-0/first"
BUILD = ASSET / "engine-builds/rep13-search-0"
CLOCK = read(OUT / "clock.json")
BASELINE = "U5313 + J-B-2048 + O96"

def cutoff(name="safe"):
    return datetime.fromisoformat(CLOCK[name]).timestamp()

def pin(path):
    return dict(path=path.relative_to(ASSET).as_posix(), sha256=sha(path), bytes=path.stat().st_size)

def open_pin(ref):
    path = ASSET / ref["path"]
    if sha(path) != ref["sha256"]:
        raise ValueError(f"Asset fingerprint changed: {path}")
    return path
