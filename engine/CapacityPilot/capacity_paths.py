"""Isolated CAPACITY-0 paths. Historical assets are opened read-only."""
from datetime import datetime
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
for part in ("TemporalLearn", "CombatValue"):
    sys.path.append(str(HERE.parent / part))

from study_paths import ASSET, read, save, sha

BASE = "46d54815b60ed040d374c8234a4d168f0a168336"
RUN = os.environ.get("CAPACITY_RUN", "first")
if not RUN.isascii() or not RUN.replace("-", "").isalnum():
    raise ValueError("Invalid CAPACITY_RUN")
OUT = REPO / "experiments/m1-rep-17-capacity-0" / RUN
RAW = ASSET / "experiment-logs/rep17-capacity-0" / RUN
BUDGET = OUT / "budget.json"


def cutoff(name):
    dt = datetime.fromisoformat(read(BUDGET)[name])
    if dt.tzinfo is None:
        raise ValueError("Budget requires an explicit timezone")
    return dt.timestamp()


def receipt(path):
    return dict(path=path.relative_to(ASSET).as_posix(), sha256=sha(path),
                bytes=path.stat().st_size)
