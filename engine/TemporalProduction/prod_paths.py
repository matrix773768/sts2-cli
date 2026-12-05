"""Isolated assets and frozen source identities for REP-12-TEMP-2A."""
import gzip
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
for name in ("CombatValue", "InfraFast1", "HardBattle", "HardLearn"):
    sys.path.insert(1, str(HERE.parent / name))

from learn_paths import ASSET, FAST, HARD, OUT as LEARN, PINS, ROOMS, TRAIN

RUN = os.environ.get("TEMP2A_RUN", "first")
if not RUN.isascii() or not RUN.replace("-", "").isalnum():
    raise ValueError("Invalid run ID")
OUT = REPO / "experiments/m1-rep-12-temp-2a" / RUN
RAW = ASSET / "experiment-logs/rep12-temp-2a" / RUN
BUILD = ASSET / "engine-builds/rep12-temp-2a" / RUN
BASE = "eec95fcbb6385e3577217e9cf33653b3d81997ba"
POLICY = "U5313+old C+O96"
FRESH = (4277000000, 100000)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pin(path):
    return dict(path=path.relative_to(ASSET).as_posix(), sha256=sha(path),
                bytes=path.stat().st_size)


def checked(ref):
    path = ASSET / ref["path"]
    if sha(path) != ref["sha256"]:
        raise ValueError(f"Asset digest differs: {path}")
    return path


def read(path):
    import orjson
    payload = path.read_bytes()
    return orjson.loads(gzip.decompress(payload) if path.suffix == ".gz" else payload)


def write(path, value, *, sync=False):
    import orjson
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = orjson.dumps(value, option=orjson.OPT_SORT_KEYS)
    if path.suffix == ".gz":
        payload = gzip.compress(payload, 1, mtime=0)
    tmp = path.with_name(path.name + ".partial")
    with tmp.open("wb") as stream:
        stream.write(payload)
        if sync:
            stream.flush()
            os.fsync(stream.fileno())
    tmp.replace(path)
    return dict(sha256=hashlib.sha256(payload).hexdigest(), bytes=len(payload))


def seal(path, value):
    if path.exists():
        if read(path) != value:
            raise ValueError(f"Frozen contract differs: {path}")
    else:
        write(path, value, sync=True)
    return sha(path)


def cutoff(key="stop_production"):
    date = datetime.fromisoformat(read(OUT / "budget.json")[key])
    if date.tzinfo is None:
        raise ValueError("Budget requires a time zone")
    return date.timestamp()


def split(world):
    # 12J worlds already exposed to value fitting cannot enter a holdout.
    if TRAIN[0] <= world < sum(TRAIN):
        return "train"
    hash_ = hashlib.sha256(f"REP12-TEMP-2A/split/{world}".encode()).digest()
    return "holdout" if int.from_bytes(hash_[:4], "big") % 20 == 0 else "train"

