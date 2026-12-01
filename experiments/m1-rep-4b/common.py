"""Read-only audit of the frozen B-01 run, with isolated evaluation workspaces."""
from pathlib import Path
import gzip
import hashlib
import json
import sys
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
RUN=REPO.parent/"rep4a1-night/B-01"
SCRATCH=REPO.parent/"rep4b-audit"
SCRATCH.mkdir(exist_ok=True)
sys.path.insert(0,str(REPO/"engine/Curriculum"))
from session import WORK, EXP, DEV, REWARD, Workers, run_jobs, read, save, torch
from online_pool import EXE
from paths import model
torch.set_num_threads(1)
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for part in iter(lambda:f.read(1024*1024),b""):h.update(part)
    return h.hexdigest()
def load(p):
    return torch.load(p,map_location="cpu",weights_only=False)
def gz(p,obj):
    p.write_bytes(gzip.compress(json.dumps(obj,separators=(",",":"),allow_nan=False).encode(),mtime=0))
def paths():
    return dict(start=REPO/"experiments/m1-rep-4a1/latest.pt",best=RUN/"best.pt",latest=RUN/"latest.pt")
def deploy(label,lock,work):
    p=paths()[label]
    assert sha(p)==lock["models"][label]["sha256"] and sha(EXE)==lock["native"]
    cp=load(p)
    db=read(WORK/"dataset.json")
    db.pop("records")
    net=model("B2",db)
    net.load_state_dict(cp["model"])
    net.eval()
    net.export(work,db)
    assert sha(work/"capacity.bin")==cp["weights"]==lock["models"][label]["weights"]
