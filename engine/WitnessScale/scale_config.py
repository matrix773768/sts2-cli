"""Frozen inputs, reusable cache, experiment outputs and selection protocol."""
import sys
import os
import re
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"WitnessLearning"))
from settings import REPO,assets,js,gz,save,zipout,stable,PIN,LIB

FREEZE="49193d9d94c56f056389ef9e72af7325cf7f9c65"
OLD=assets.resolve("experiment-logs/rep9c0-v1")
OLD_CACHE=assets.resolve("tactical-labels/rep9c0-v1")
OLD_MODEL=assets.resolve("checkpoints/rep9c0-v1")
RUN_NAME=os.environ.get("REP9C1_RUN","rep9c1-scale-v1")
if not re.fullmatch(r"rep9c1-[a-zA-Z0-9_-]+",RUN_NAME):
    raise ValueError("REP9C1_RUN must be a single rep9c1-* directory name")
RUN=assets.resolve("experiment-logs/"+RUN_NAME)
CACHE=assets.resolve("tactical-labels/r3-witness-inputs-v1")
MODELS=assets.resolve("checkpoints/"+RUN_NAME)
RESULT=REPO/"experiments/m1-rep-9c1" if RUN_NAME=="rep9c1-scale-v1" else RUN/"release"
for directory in (RUN,CACHE,MODELS,RESULT):directory.mkdir(parents=True,exist_ok=True)
OLD_LEDGER=js(REPO/"experiments/m1-rep-9c0/ledger.json")
TRAIN_SEED=903001
STAGES=(1,5,10,20,50)
def old_ref(path):
    rel=path.relative_to(assets.ROOT).as_posix()
    ref=next(q for q in OLD_LEDGER["artifacts"] if q["path"]==rel)
    return assets.verify(ref)
def weight(tag):
    if tag=="A":return PIN["weights"]
    if tag.startswith("old-"):return next(r["checkpoint"]["weights"] for r in js(OLD/"curves.json") if r["epoch"]==int(tag[4:]))
    return js(MODELS/tag/"files.json")["weights"]
