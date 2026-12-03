"""REP-11B namespaces and frozen experiment contract."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ActOne"))
import produce as native
from produce import assets, read, save, zipped, REPO
from cache import CACHE as OLD_CACHE

OUT = REPO / "experiments/m1-rep-11b"
DATA = assets.resolve("trajectories/rep11b-v1")
LOG = assets.resolve("experiment-logs/rep11b-v1")
MODELS = assets.resolve("checkpoints/rep11b-v1")
CACHE = LOG / "encoded-dag-v2"
START = native.START + 16384
CONF = 4140000000
ARMS = ["C-small-long", "B-large", "C-large"]
OLD = REPO / "experiments/m1-rep-11a"
DEADLINE = float(os.environ.get("REP11B_DEADLINE", "1796279700"))  # 14:35 Shanghai, 2026-12-03
for folder in (OUT, DATA, LOG, MODELS, CACHE):
    folder.mkdir(parents=True, exist_ok=True)

def bind_collector():
    pins = read(OLD / "model-index.json")
    for entry in [pins["combat"], pins["outside"], pins["binaries"]["rep11a"], pins["binaries"]["rep11a_live4"]]:
        assets.verify(entry)
    native.DATA = DATA
    native.LOG = LOG
