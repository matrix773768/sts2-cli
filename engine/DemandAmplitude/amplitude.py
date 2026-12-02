"""Frozen REP-9D.2A dependencies and isolated research assets."""
import os,sys,time,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"JointExploration"))
from joint import OUT as PREV, RESULT as OLD_RESULT, OLD, EXE as BASE, FROZEN, GRID, HEAD, PIN, REPO, assets, stable, save, gz, js, zipout, workers, run, task, extract, Pool, fingerprint, NEUTRAL
NAME=os.environ.get("REP9D2A1_RUN","rep9d2a1-v1")
if not NAME.startswith("rep9d2a1-") or Path(NAME).name!=NAME:raise ValueError(NAME)
OUT=assets.resolve("experiment-logs/"+NAME);OUT.mkdir(exist_ok=True)
RESULT=REPO/"experiments/m1-rep-9d2a1" if NAME=="rep9d2a1-v1" else OUT/"release"
RESULT.mkdir(exist_ok=True)
BUILD=assets.resolve("engine-builds/"+NAME)
EXE=BUILD/"target/release/rep4a1.exe"
LEVELS=[0,.5,1,2,4,8]
TARGET=384
