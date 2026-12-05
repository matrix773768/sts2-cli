"""Pinned sources and isolated TEMP-1 outputs."""
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
for part in ("CombatValue", "InfraFast1", "HardBattle", "HardLearn"):
    sys.path.insert(1, str(HERE.parent / part))

from learn_paths import ASSET, FAST, HARD, OUT as LEARN, PINS, bind, pinned, read, save, sha

RUN = os.environ.get("TEMP1_RUN", "first")
if not RUN.isascii() or not RUN.replace("-", "").isalnum():
    raise ValueError("Invalid experiment ID")
assert LEARN.name == FAST.name == "first"
OUT = REPO / "experiments/m1-rep-12-temp-1" / RUN
RAW = ASSET / "experiment-logs/rep12-temp-1" / RUN
REVIEW = LEARN.parent / "review"
BASE = "bc9260b6e2b3b4d7fb6d5a2e73f1aa3eb042aa30"


def native_context():
    from pipeline import Lane, Native, p
    import pipeline

    RAW.mkdir(parents=True, exist_ok=True)
    pipeline.RAW = p.native.LOG = p.wire.LOG = RAW
    lane = Lane("O96", "compact")
    b = read(FAST / "build-compact.json")["O64"]
    assert lane.exe == pinned(dict(path=b["binary"], sha256=b["sha256"]))
    return p, lane, Native, pinned(PINS["greedy"])
