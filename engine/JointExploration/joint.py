"""Frozen dependencies and separate REP-9D.2A output namespace."""
import os, sys, time, shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"CapacitySurvey"))
from survey import OUT as OLD, RESULT as PREVIOUS, EXE, FROZEN, GRID, HEAD, PIN, REPO, assets, stable, save, gz, js, zipout
from survey import workers, run, fulljob, fight, expanded, split, Dataset
from survey_panels import choose, exclusions
from candidates import task, extract, Pool, fingerprint
from archive import unpack, record
RUN_NAME=os.environ.get("REP9D2A_RUN","rep9d2a-v1")
if not RUN_NAME.startswith("rep9d2a-") or "/" in RUN_NAME or "\\" in RUN_NAME:raise ValueError(RUN_NAME)
OUT=assets.resolve("experiment-logs/"+RUN_NAME)
OUT.mkdir(exist_ok=True)
RESULT=REPO/"experiments/m1-rep-9d2a" if RUN_NAME=="rep9d2a-v1" else OUT/"release"
RESULT.mkdir(exist_ok=True)
NEUTRAL=js(REPO/"experiments/m1-rep-9d0/checkpoints.json")["B"]["native"]
START=3782000000
TARGET=640
