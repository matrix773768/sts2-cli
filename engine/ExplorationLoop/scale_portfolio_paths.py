"""Use a new root registry, output tree and fixed clock for PORTFOLIO-2B."""
from datetime import datetime
import os

from pilot_portfolio_paths import ASSET, EXP, HERE, REPO, NAMES, checked, digest, pin, read, save

PILOT=EXP/"m1-rep-15-portfolio-2a"
RUN=os.environ.get("PORTFOLIO_SCALE_RUN","first")
if not RUN.isascii() or not RUN.replace("-","").isalnum():
    raise ValueError("invalid PORTFOLIO_SCALE_RUN")
OUT=EXP/("m1-rep-15-portfolio-2b" if RUN=="first" else f"m1-rep-15-portfolio-2b-{RUN}")
RAW=ASSET/"experiment-logs/rep15-portfolio-2b"/RUN
CLOCK=read(OUT/"clock.json")
DRAWS=100
DOSES=(4,8,16,32,64,100)
FIRST=4255000000
SOURCE_COUNT=512


def cutoff(stage):
    return datetime.fromisoformat(CLOCK[stage]).timestamp()
