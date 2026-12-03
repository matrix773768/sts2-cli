"""Frozen REP-11D experiment locations and allocation."""
import sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"ActOneNatural"))
import settings as prior
from settings import assets,REPO,read,save,zipped,native
OUT=REPO/"experiments/m1-rep-11d"
LOG=assets.resolve("experiment-logs/rep11d-v1")
MODELS=assets.resolve("checkpoints/rep11d-v1")
DATA=assets.resolve("trajectories/rep11d-v1")
for p in (OUT,LOG,MODELS,DATA):p.mkdir(exist_ok=True,parents=True)
BEGIN=1796285168
END=BEGIN+165*60
CUTOFF=END-23*60
TARGET=131072
MILESTONES=(49152,65536,98304,131072)
MILE=4170000000
CONF=4180000000
def parent():return read(prior.OUT/"model-index.json")
def historical(tag):return assets.verify(parent()["checkpoints"]["B-XL/"+tag])
def checkpoint(tag):return MODELS/f"B-XL-{tag}.pt"
def now():return time.time()
def pins():
    d=parent()
    items={**d["checkpoints"],"combat":d["combat"],"outside":d["outside"],**d["binaries"],"retained-c-large":d["retained_c_large"]}
    for p in items.values():assets.verify(p)
    return {k:v["sha256"] for k,v in items.items()}
