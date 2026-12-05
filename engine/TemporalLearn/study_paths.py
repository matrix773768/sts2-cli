"""Paths, identities, and deadlines for the independent TEMP-2B study."""
from datetime import datetime
import hashlib
import os
from pathlib import Path
import sys

# CUDA uses an existing isolated Torch runtime. An optional compatible site
# supplies the repository's dependencies after that runtime's own packages.
if compat := os.environ.get("TEMP2B_COMPAT_SITE"):
    sys.path.append(compat)

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
for part in ("TemporalProduction", "TemporalValueV2", "TemporalValue", "InfraFast1", "HardBattle", "HardLearn"):
    path = str(HERE.parent / part)
    if path not in sys.path:
        sys.path.append(path)

from revision_paths import ASSET, FAST, HARD, LEARN, PINS, REVIEW, bind, pinned, read, save, sha

BASE = "8bf059454b378f5e336974b10c59eefdd3e13f61"
INIT = "f458862aa8b32500a63ef181087d37e4789cc334c22c43e02b8b3ea91aa6fe3a"
OLD = "b856134a2bdf546315a364adaf0bd4251f140c9f05053438f95ca64ee39584d9"
OUT = REPO/"experiments/m1-rep-12-temp-2b/first"
RAW = ASSET/"experiment-logs/rep12-temp-2b/first"
V2 = REPO/"experiments/m1-rep-12-temp-1.1/first"
TWO_A = REPO/"experiments/m1-rep-12-temp-2a/first"
INDEX = TWO_A/"shard-index.json.gz"
ROOMS = ("Elite", "Boss")
SCHEMA = "sts2.rep12.temporal-c.v2"
ARCH = "sts2.rep12.temporal-value.v2"
RULES = "0.113.0/A10/act1/solo/no-dread"
SEED = 12082026
STEPS = (0,512,1024,2048,4096,8192,16384,24576,32768)
EVAL_STEPS = (2048,4096,8192,16384,24576,32768)
DEV_RANGE = (4277200000,8192)
GPU_PYTHON = REPO.parent/"rep3e-build/venv/Scripts/python.exe"


def cutoff(key="deadline"):
    return datetime.fromisoformat(read(OUT/"budget.json")[key]).timestamp()


def stamp(obj):
    import orjson
    return hashlib.sha256(orjson.dumps(obj,option=orjson.OPT_SORT_KEYS)).hexdigest()


def seal(p, value):
    if p.exists():
        if stamp(read(p)) != stamp(value):
            raise ValueError(f"Frozen identity differs: {p}")
    else:
        save(p,value)
    return sha(p)
