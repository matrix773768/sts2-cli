"""Paths and receipts for the independent REP-12I development study."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ASSET = REPO.parent / "sts2-assets"
RUN = os.environ.get("HARD_RUN", "first")
assert RUN.isascii() and RUN.replace("-", "").isalnum()
OUT = REPO / "experiments/m1-rep-12i-hard"
RAW = ASSET / "experiment-logs/rep12i-hard" / RUN
if RUN != "first":
    OUT = OUT / RUN
sys.path.append(str(HERE.parent / "InfraFast1"))
from guard import cpu

FIRST = 4294900000
MAX_WORLDS = 4096
QUOTA = 512
ROOMS = ("Elite", "Boss")
LANES = 14
FAST = REPO / "experiments/m1-infra-fast-1/first"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    payload = path.read_bytes()
    return json.loads(gzip.decompress(payload) if path.suffix == ".gz" else payload)


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    if path.suffix == ".gz":
        raw = gzip.compress(raw, 1, mtime=0)
    tmp = path.with_suffix(".partial")
    tmp.write_bytes(raw)
    tmp.replace(path)


def bind(path):
    return dict(path=path.relative_to(ASSET).as_posix(), sha256=sha(path))


def pinned(pin):
    path = ASSET / pin["path"]
    assert sha(path) == pin["sha256"], path
    return path


def key(job):
    return job["seed"], len(job["prefix"])


def clock():
    import time
    return time.perf_counter(), cpu()


def delta(before, after):
    return dict(wall=after[0] - before[0], cpu=after[1] - before[1])
