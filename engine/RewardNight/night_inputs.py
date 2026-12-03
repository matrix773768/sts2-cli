"""Frozen inputs, isolated native workers and atomic experiment records."""
import gzip
import hashlib
import json
import os
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from shutil import copyfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.append(str(REPO/"tools"))
import research_assets as assets
sys.path.append(str(HERE.parent/"Capacity"))
from workers import Workers

def read(path):
    return json.loads(path.read_bytes())

def zipped(path):
    with gzip.open(path,"rb") as stream:
        return json.load(stream)

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp=path.with_name(path.name+".writing")
    with (gzip.open(temp,"wt",encoding="utf8",compresslevel=2) if path.suffix==".gz" else temp.open("w",encoding="utf8")) as f:
        json.dump(data,f,allow_nan=False,separators=(",",":"))
    os.replace(temp,path)

OUT=REPO/"experiments/m1-rep-10a"
CFG=read(OUT/"contract.json")
LOG=assets.resolve("experiment-logs/rep10a-v1")
MODEL=assets.resolve("checkpoints/rep10a-v1")
LOG.mkdir(exist_ok=True,parents=True)
OLD=assets.resolve("experiment-logs/rep9b-v1")
INDEX=read(REPO/"experiments/m1-rep-9c1/checkpoints.json")
EXE=assets.verify(read(REPO/"experiments/m1-rep-9b/assets.json")["native"][0])
OUTSIDE=assets.resolve("experiment-logs/rep7b-outside-v1/rep5")
assert assets.sha(OUTSIDE/"capacity.bin")==read(REPO/"experiments/m1-rep-7b1-final/checkpoints.json")["outside_rep5_sha256"]
def deadline(key):
    return datetime.fromisoformat(CFG[key]).timestamp()

def stable(*args):
    return hashlib.sha256(json.dumps(args,separators=(",",":")).encode()).hexdigest()

def full(seed,**kw):
    return dict(task="A",seed=seed,rng=seed,eval=True,sample=False,assist=False,local=True,upgrade=True,prune=True,temperature=1.5)|kw

def fight(r,h=0,**kw):
    return {k:r[k] for k in ("seed","floor","room","act","boss","enc","prefix")}|dict(task="C",pct=h,rng=r["seed"],sample=False,eval=True,assist=r.get("assist",False),local=True,upgrade=True,prune=True,temperature=1.5,reward_version=CFG["reward"])|kw

def stage(r):
    return "boss"+str(r["boss"]) if r["boss"]>=2 else "act"+str(r["act"])

def rows(w,jobs):
    result=[r for folder in w.collect(jobs) for r in read(folder/"episodes.json")]
    if [(r["seed"],r["rng"]) for r in result]!=[(j["seed"],j["rng"]) for j in jobs]:
        raise ValueError("native job ordering")
    return result

@contextmanager
def workers(folder,count=8):
    os.environ["REP6B_OUTSIDE"]=str(OUTSIDE)
    with tempfile.TemporaryDirectory(dir=LOG,prefix="native-") as tmp:
        scratch=Path(tmp)
        for n in ("capacity.bin","capacity.json"):copyfile(folder/n,scratch/n)
        w=Workers(EXE,REPO/"experiments",scratch,count)
        try:
            w.publish()
            yield w
        finally:w.close()
