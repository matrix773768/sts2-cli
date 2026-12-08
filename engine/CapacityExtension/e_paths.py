"""Isolated CAPACITY-1E contract and frozen upstreams."""
from datetime import datetime, timedelta
from pathlib import Path
import os
import sys

HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE.with_name("CapacityStudy")))
from capacity_study import ASSET,REPO,PILOT,OUT as PRIMARY,cutoff as primary_cutoff,read,receipt,save,seal as check_seal,sha,verify_asset

RUN=os.environ.get("CAPACITY1E_RUN","first")
if not RUN.isascii() or not RUN.replace("-","").isalnum():
    raise ValueError("Invalid CAPACITY1E_RUN")
OUT=REPO/"experiments/m1-rep-17-capacity-1e"/RUN
RAW=ASSET/"experiment-logs/rep17-capacity-1e"/RUN
FIRST=OUT.parent/"first"
MODE=RUN if RUN in ("large","reserve") else "factorial"
BUDGET=OUT/"budget.json"
SCHEDULE=(0,512,2048,8192,16384,32768,65536,98304,131072)
ARMS=("L40","L256") if MODE=="large" else ("A40","A256","B40","B256")
WIDTH={"A40":"W40","A256":"W256","B40":"W40","B256":"W256","L40":"W40","L256":"W256"}
FRESH={"factorial":(3986000000,100096),"large":(3986400000,100096),"reserve":(3986600000,100096)}[MODE]
CONFIRM={
    "factorial":{"hard":(3986200000,4096),"natural":(3986220000,1024)},
    "large":{"hard":(3986520000,4096),"natural":(3986540000,1024)},
    "reserve":{},
}[MODE]
TEMP2A=REPO/"experiments/m1-rep-12-temp-2a/first"
NIGHT=REPO/"experiments/m1-rep-12-temp-2c-night/first/value"
NIGHT_RAW=ASSET/"experiment-logs/rep12-temp-2c-night/first"
CUDA=REPO.parent/"rep3e-build/venv/Scripts/python.exe"

def seal(path,value):
    check_seal(path,value)
    return sha(path)


def primary_archived():
    path=PRIMARY/"archive.json"
    book=read(path)
    assert book["active_after"]==0 and read(PRIMARY/"training-end.json")["common"]==131072
    assert set(read(PRIMARY/"native-confirmation.json"))=={"hard","natural"}
    assert read(PRIMARY/"conditional-confirmation-32.json")["dose_per_batch"]==32
    return sha(path)


def open_budget():
    original=read(PRIMARY/"budget.json")
    clock=(datetime.fromisoformat(original["train_stop"])-timedelta(hours=3)).isoformat()
    if MODE=="large":
        clock=read(FIRST/"remaining-allocation.json")["large_data_stop"]
    elif MODE=="reserve":
        clock=original["eval_stop"]
    seal(BUDGET,dict(original_start=original["start"],deadline=original["deadline"],reap=original["reap"],
                     eval_stop=original["eval_stop"],train_stop=original["train_stop"],data_stop=clock,
                     primary_archive_sha256=primary_archived()))


def cutoff(name="data_stop"):
    if name=="data_stop":
        return datetime.fromisoformat(read(BUDGET)[name]).timestamp()
    return primary_cutoff(name)
