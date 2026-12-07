"""Frozen controls and absolute Windows Job deadlines for PORTFOLIO-5B."""
from datetime import datetime

from route_portfolio_paths import ASSET, ENCOUNTERS, HERE, JB, NAMES, NIGHT, OUT as P5A, P2B, P4A, RAW as OLD_RAW, REPO, checked, digest, pin, read, save

OUT=REPO/"experiments/m1-rep-15-portfolio-5b"
RAW=ASSET/"experiment-logs/rep15-portfolio-5b/first"
CLOCK=read(OUT/"clock.json")
FIRST=4255200000
MAX_WORLDS=8192
TARGET=2048
WORKERS=12
ELITE=ENCOUNTERS[:6]
BOSS=ENCOUNTERS[6:]
FIXED={JB:JB,"B-16384":"TEMP-2C-B-16384","N1-65536":"TEMP-2C-N1-65536"}
R0="R0-argmax"
R1="R1-public-fallback"
ARMS=tuple(FIXED)+(R0,R1)


def cutoff(name):
    return datetime.fromisoformat(CLOCK[name]).timestamp()
