"""Isolated CEILING-0 clocks and immutable source references."""
from datetime import datetime
import re

from act_portfolio_paths import ASSET, HERE, OUT as P5C, REPO, checked, digest, pin, read, save

OUT=REPO/"experiments/m1-rep-16-ceiling-0"
RAW=ASSET/"experiment-logs/rep16-ceiling-0"
DEPS=RAW/"dependencies"
CLOCK=read(OUT/"clock.json")
WORKERS=12


def cutoff(label):
    iso=re.sub(r"(\.\d{6})\d+(?=[+-])",r"\1",CLOCK[label])
    return datetime.fromisoformat(iso).timestamp()
