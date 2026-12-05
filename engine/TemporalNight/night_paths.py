"""Separate TEMP-2C archive and immutable historical inputs."""
from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("TemporalLearn")))
import study_paths as historical

REPO = historical.REPO
ASSET = historical.ASSET
OUT = REPO / "experiments/m1-rep-12-temp-2c-night/first"
RAW = ASSET / "experiment-logs/rep12-temp-2c-night/first"
CONTRACT = REPO / "docs/m1-rep-12-temp-2c-night-contract.md"
BASE = "75e86398386c7537e0fdcc9f78033ec9432f8974"
START = 32768
EXTENDED = (40960, 49152, 57344, 65536)
MATCHED = historical.STEPS
T1_SHA = "a9da807454b3c79a4e69d9996aa3874192d47b3cf740908fad7de9b57ebd1487"

read, save, sha, seal = historical.read, historical.save, historical.sha, historical.seal


def cutoff(key="deadline"):
    return datetime.fromisoformat(read(OUT / "budget.json")[key]).timestamp()


def arm_directory(arm):
    return OUT / "value" / arm
