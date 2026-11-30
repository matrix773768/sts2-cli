"""REP-3E uses the frozen CPU adapter and an isolated CUDA torch wheel."""
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "Capacity"))
from throughput import WORK, SCRATCH, EXE, EXP, prior, peak, FORMS, model, batch

ROOT = Path(os.environ.get("REP3E_WORK", REPO.parent / "rep3e-build"))
OUT = Path(os.environ.get("REP3E_RESULTS", REPO / "experiments/m1-rep-3e"))
OUT.mkdir(parents=True,exist_ok=True)
NATIVE = EXE.with_name("rep3d.exe")
