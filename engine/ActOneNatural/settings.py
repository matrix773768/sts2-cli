"""Immutable REP-11C asset locations and world allocation."""
from pathlib import Path
import sys, time
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ActOneScale"))
from scale import native, assets, read, save, zipped, REPO, OLD_CACHE, CACHE as B_CACHE
OLD = REPO/"experiments/m1-rep-11b"
OUT = REPO/"experiments/m1-rep-11c"
DATA = assets.resolve("trajectories/rep11c-v1")
CACHE = assets.resolve("experiment-logs/rep11c-v1")/"encoded"
LOG = CACHE.parent
MODELS = assets.resolve("checkpoints/rep11c-v1")
START = 4120065536
CONF = 4160000000
MILE = 4170000000
BEGIN = 1796276830  # 13:47:10 Shanghai
ORIGINAL_END = BEGIN + 90*60
END = ORIGINAL_END + 30*60  # User-authorized REP-11C extension; preserve panel reserve.
for p in (DATA,CACHE,LOG,OUT,MODELS): p.mkdir(exist_ok=True,parents=True)
def bind():
    archive=read(OLD/"model-index.json")
    for item in (archive["combat"],archive["outside"],*archive["binaries"].values()):
        assets.verify(item)
    native.DATA=DATA
    native.LOG=LOG
def baseline():
    return assets.verify(read(OLD/"model-index.json")["checkpoints"]["B-large/8192"])
