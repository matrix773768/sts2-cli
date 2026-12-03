"""Isolated performance assets and the frozen REP-11C context."""
import sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"ActOneNatural"))
import settings as frozen
from compact import load_training
from train import historical_panel,torch,Value,F,np,learning,store_state,predict_panel
from features import batch
from settings import assets,REPO,read,save
OUT=REPO/"experiments/m1-rep-11c1"
LOG=assets.resolve("experiment-logs/rep11c1-perf")
for path in [OUT,LOG]:path.mkdir(parents=True,exist_ok=True)
DEADLINE=1796284343
def source():
    return read(frozen.OUT/"model-index.json")["checkpoints"]["B-XL/8192"]
def emit(name,obj):save(OUT/(name+".json"),obj)
