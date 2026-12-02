"""Isolated REP-9D outputs and read-only access to the frozen run."""
from pathlib import Path
import sys, os, re
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"WitnessScale"))
from store import Frames, snapshot, readonly
from scale_config import PIN, assets, stable, save, zipout, gz, js, REPO
name=os.environ.get("REP9D_RUN","rep9d0-hp-v2")
assert re.fullmatch(r"rep9d0-[\w-]+",name)
OUT=assets.resolve("experiment-logs/"+name)
OUT.mkdir(exist_ok=True)
RELEASE=REPO/"experiments/m1-rep-9d0" if name=="rep9d0-hp-v2" else OUT/"release"
RELEASE.mkdir(exist_ok=True)
SEED=904001
def remaining(goal,damage,loss):
    return max(0,goal[0]-damage),goal[1]-loss

def held(goal):
    return (goal[0]*7+goal[1]*11)%13==3
