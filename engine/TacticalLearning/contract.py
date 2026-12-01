"""Paths and immutable field order shared by native and CUDA adapters."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
ROOT=REPO.parent
sys.path.insert(0,str(REPO/"tools"))
import research_assets as assets
OUT=REPO/"experiments/m1-rep-7b"
BUILD=assets.resolve("engine-builds/rep7b-v1")
EXE=BUILD/"target/release/rep4a1.exe"
FIELDS=((3,4,5,6,13,14,15,16),(0,1,2,5,6,7,8,9),(0,1,2,3,4,5,6,7))
TASKS=("damage","total","block","energy","hp","kill","threat","potential_damage","potential_total","potential_block","potential_kill","potential_threat","min_loss","safe_damage")
SCALES=(32,32,32,5,32,1,32,32,32,32,1,32,32,32)
