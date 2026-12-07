"""Frozen CAPACITY-1 runtime paths and durable experiment identities."""
from datetime import datetime
from functools import lru_cache
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.append(str(HERE.with_name("CapacityPilot")))
from capacity_paths import ASSET, read, receipt, save, sha
from model import ARMS, load_deploy

BASE = "bce6b64c1e5704c8488d73fa458d76d6c9dea114"
RUN = os.environ.get("CAPACITY1_RUN", "first")
if not RUN.isascii() or not RUN.replace("-", "").isalnum():
    raise ValueError("Invalid CAPACITY1_RUN")
OUT = REPO/"experiments/m1-rep-17-capacity-1"/RUN
RAW = ASSET/"experiment-logs/rep17-capacity-1"/RUN
PILOT = REPO/"experiments/m1-rep-17-capacity-0/first"
BUDGET = OUT/"budget.json"
POINTS = (0,512,2048,8192,16384,32768,65536,98304,131072)
BATTLE_POINTS = (8192,32768,65536,98304,131072)
ARM_ORDER = tuple(ARMS)
BLOCK = 1024
ANCHOR = 65536


@lru_cache
def cutoff(key):
    stamp = datetime.fromisoformat(read(BUDGET)[key])
    if stamp.tzinfo is None:
        raise ValueError("Expected timezone in budget")
    return stamp.timestamp()


def verify_asset(pin):
    path = ASSET/pin["path"]
    if path.stat().st_size != pin.get("bytes", path.stat().st_size) or sha(path) != pin["sha256"]:
        raise ValueError(f"Fingerprint mismatch: {path}")
    return path


def seal(path, data):
    if path.is_file():
        if read(path) != data:
            raise ValueError(f"Frozen identity differs: {path}")
    else:
        save(path,data)


def pilot_model(arm):
    pin = read(PILOT/"fixed-menus.json")["deployment"][arm]
    model, identity = load_deploy(verify_asset(pin),pin["sha256"])
    if identity["arm"] != arm or identity["updates"] != 0:
        raise ValueError("Expected CAPACITY-0 step-zero scorer")
    return model,pin


def lr(step):
    return .00035 if step<=ANCHOR else .0001
