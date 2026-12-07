"""Distinct PORTFOLIO-5C archive and absolute cutoffs."""
from datetime import datetime

from verify_portfolio_paths import ASSET, HERE, JB, NIGHT, OUT as P5B, P2B, P4A, P5A, REPO, checked, digest, pin, read, save

OUT=REPO/"experiments/m1-rep-15-portfolio-5c"
RAW=ASSET/"experiment-logs/rep15-portfolio-5c/first"
CLOCK=read(OUT/"clock.json")
FIRST=4255300000
PILOT_FIRST=4255310000
TARGET=4096
MINIMUM=2048
WORKERS=14
PAIR_CHUNK=6
WAVE=168
TEMP=REPO/"experiments/m1-rep-12-temp-2c-night/first"
TEACHER_B="TEMP-2C-B-16384"
ARMS=("A","B-Hard")
HARD_ROOMS={"Elite","Boss"}
ORDINARY_ROOMS={"Weak","Normal","Ordinary"}


def cutoff(key):
    return datetime.fromisoformat(CLOCK[key]).timestamp()
