"""Frozen inputs and isolated run paths for the equal-budget survey."""
import os,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"DemandActor"))
from demand_config import assets,REPO,stable,save,zipout,gz,js,PIN
from native_jobs import Dataset,workers,run,fight,fulljob,script,held_worlds
from config import split
from replay import expanded,resume_job
from native_build import EXE as FROZEN,replace
NAME=os.environ.get("REP9D1_RUN","rep9d1-v1")
assert re.fullmatch(r"rep9d1-[\w-]+",NAME)
OUT=assets.resolve("experiment-logs/"+NAME)
OUT.mkdir(exist_ok=True)
BUILD=assets.resolve("engine-builds/"+NAME)
EXE=BUILD/"target/release/rep4a1.exe"
RESULT=REPO/"experiments/m1-rep-9d1" if NAME=="rep9d1-v1" else OUT/"release"
RESULT.mkdir(exist_ok=True)
GRID=[[a,l] for l in (0,4,12) for a in (6,18,30)]
HEAD=js(REPO/"experiments/m1-rep-9d0/checkpoints.json")["C"]["native"]
