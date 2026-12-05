"""Paths, split identities and deadlines for REP-12J."""
import os
import sys
from datetime import datetime
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
for module in ("HardBattle","InfraFast1"):
    # Windows spawn inherits the parent's search path after historic modules
    # add their own guard.py. Resolve the FAST-1 Job API before those modules.
    sys.path.insert(1,str(HERE.parent/module))
from hard_paths import ASSET,FAST,bind,clock,delta,pinned,read,save,sha

RUN=os.environ.get("LEARN_RUN","first")
assert RUN.isascii() and RUN.replace("-","").isalnum()
OUT=REPO/"experiments/m1-rep-12j-hard-learn"/RUN
RAW=ASSET/"experiment-logs/rep12j-hard-learn"/RUN
MODELS=ASSET/"checkpoints/rep12j-hard-learn"/RUN
HARD=REPO/"experiments/m1-rep-12i-hard"
HIST=REPO/"experiments/m1-rep-12h-night"
ROOMS=("Elite","Boss")
TRAIN=(4294920000,16000)
CONFIRM_HARD=(4294940000,2048)
CONFIRM_NATURAL=(4294944096,64)
MARKS=(0,512,1024,2048,4096,8192,12288,16384)
PINS=read(HIST/"protocol.json")["assets"]


def deadline(name):
    d=datetime.fromisoformat(os.environ[name])
    assert d.tzinfo is not None
    return d.timestamp()


def seal(path,value):
    if path.exists():
        assert read(path)==value,path
    else:
        save(path,value)
    return sha(path)
