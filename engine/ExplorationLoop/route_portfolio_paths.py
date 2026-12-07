"""Absolute stage clocks and frozen source directories for PORTFOLIO-5A."""
from datetime import datetime

from special_portfolio_paths import ASSET, ENCOUNTERS, HERE, JB, NAMES, NIGHT, REPO, checked, digest, pin, read, save

OUT=REPO/"experiments/m1-rep-15-portfolio-5a"
RAW=ASSET/"experiment-logs/rep15-portfolio-5a/first"
P2B=REPO/"experiments/m1-rep-15-portfolio-2b"
P4A=REPO/"experiments/m1-rep-15-portfolio-4a"
CLOCK=read(OUT/"clock.json")


def cutoff(stage):
    return datetime.fromisoformat(CLOCK[stage]).timestamp()
