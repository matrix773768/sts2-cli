"""Isolated CPU-only classic review paths."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
for name in ("CapacityExtension","TemporalNight"):
    sys.path.append(str(HERE.with_name(name)))

from e_paths import ASSET,REPO,PRIMARY,OUT as EXT,read,receipt,save,seal,sha,verify_asset

OUT=REPO/"experiments/m1-rep-17-capacity-review"
RAW=ASSET/"experiment-logs/rep17-capacity-review/first"
HISTORY=REPO/"experiments/m1-rep-12j-hard-learn/review"
LOOP=REPO/"experiments/m1-rep-14-loop-2-large"
BASE="2ace7e00cb4a75e3a61e75b1fac8fcd65415e597"
SEEDS=(4294940465,4294940452,4294940481,4294940013,4294940494)
