"""Fixed assets and isolated outputs for TEMP-1.1."""
import importlib.util
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(1, str(HERE.parent / "TemporalValue"))

from temp_paths import ASSET, FAST, HARD, LEARN, PINS, REVIEW, bind, pinned, read, save, sha

RUN = os.environ.get("TEMP11_RUN", "first")
if not RUN.isascii() or not RUN.replace("-", "").isalnum():
    raise ValueError("Invalid revision run ID")
OUT = REPO / "experiments/m1-rep-12-temp-1.1" / RUN
RAW = ASSET / "experiment-logs/rep12-temp-1.1" / RUN
V1_OUT = REPO / "experiments/m1-rep-12-temp-1/first"
PRODUCTION = REPO / "experiments/m1-rep-12-temp-2a/first"
BASE = "85e4ce2b82f6e61b4d871261e0be942e2922f5b0"


def native_context():
    import pipeline
    from pipeline import Lane, Native, p

    RAW.mkdir(parents=True, exist_ok=True)
    pipeline.RAW = p.native.LOG = p.wire.LOG = RAW
    lane = Lane("O96", "compact")
    seal = read(FAST / "build-compact.json")["O64"]
    assert lane.exe == pinned(dict(path=seal["binary"], sha256=seal["sha256"]))
    return p, lane, Native, pinned(PINS["greedy"])



def load_v1_tool(name):
    spec = importlib.util.spec_from_file_location(f"temp1_frozen_{name}", HERE.parent / "TemporalValue" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
