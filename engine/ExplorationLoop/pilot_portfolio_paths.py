"""Scoped paths and frozen identities for REP-15-PORTFOLIO-2A."""
from datetime import datetime
import os

from portfolio_paths import EXP, ASSET, HERE, REPO, checked, digest, pin, read, save

RUN=os.environ.get("PORTFOLIO_PILOT_RUN","first")
if not RUN.isascii() or not RUN.replace("-","").isalnum():
    raise ValueError("invalid PORTFOLIO_PILOT_RUN")
OUT=EXP/("m1-rep-15-portfolio-2a" if RUN=="first" else f"m1-rep-15-portfolio-2a-{RUN}")
RAW=ASSET/"experiment-logs/rep15-portfolio-2a"/RUN
CLOCK=read(OUT/"clock.json")
HISTORY=EXP/"m1-rep-15-portfolio-0"
NAMES=("J-B","TEMP-2C-N1-65536","E16-G10","12I-O96","TEMP-2C-B-16384")
DRAWS=32
FIRST=4254900000
SOURCE_COUNT=256


def cutoff(stage):
    return datetime.fromisoformat(CLOCK[stage]).timestamp()
