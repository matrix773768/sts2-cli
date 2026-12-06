"""Absolute deadlines and distinct assets for the portfolio night study."""
from datetime import datetime
import os

from portfolio_paths import ASSET, EXP, HERE, REPO, checked, digest, pin, read, save

RUN=os.environ.get("PORTFOLIO_NIGHT_RUN","first")
if not RUN.isascii() or not RUN.replace("-","").isalnum():
    raise ValueError("invalid PORTFOLIO_NIGHT_RUN")
OUT=EXP/("m1-rep-15-portfolio-3-night" if RUN=="first" else f"m1-rep-15-portfolio-3-night-{RUN}")
RAW=ASSET/"experiment-logs/rep15-portfolio-3-night"/RUN
CLOCK=read(OUT/"clock.json")
P2B=EXP/"m1-rep-15-portfolio-2b"
P2A=EXP/"m1-rep-15-portfolio-2a"
NAMES=("J-B","TEMP-2C-N1-65536","E16-G10","12I-O96","TEMP-2C-B-16384")
JB, B=NAMES[0], NAMES[-1]
ROOMS=("Ordinary","Elite","Boss")
WORKERS=14
BLOCK=16
BATCH_SELECT=64
BATCH_HOLD=32


def cutoff(stage):
    return datetime.fromisoformat(CLOCK[stage]).timestamp()


def keys(root,namespace,n):
    values=[int(digest(["p3-conditions-v1",namespace,root,i])[:16],16)&((1<<63)-1) for i in range(n)]
    assert len(set(values))==n
    return values
