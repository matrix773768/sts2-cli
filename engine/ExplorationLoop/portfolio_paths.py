"""Scoped PORTFOLIO-0 output and pinned archive utilities."""
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import json
import os

from loop1_paths import ASSET, HERE, REPO, read, save

RUN=os.environ.get("PORTFOLIO_RUN","first")
if not RUN.isascii() or not RUN.replace("-","").isalnum():
    raise ValueError("invalid PORTFOLIO_RUN")
OUT=REPO/"experiments"/("m1-rep-15-portfolio-0" if RUN=="first" else f"m1-rep-15-portfolio-0-{RUN}")
RAW=ASSET/"experiment-logs/rep15-portfolio-0"/RUN
EXP=REPO/"experiments"
CLOCK=read(OUT/"clock.json")


def cutoff(stage):
    return datetime.fromisoformat(CLOCK[stage]).timestamp()


def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()


def pin(path):
    return dict(path=path.relative_to(ASSET).as_posix(),sha256=sha256(path.read_bytes()).hexdigest(),
                bytes=path.stat().st_size)


def checked(ref):
    path=ASSET/ref["path"]
    data=path.read_bytes()
    if sha256(data).hexdigest()!=ref["sha256"] or ("bytes" in ref and ref["bytes"]!=len(data)):
        raise ValueError(f"fingerprint mismatch {path}")
    return path,data
