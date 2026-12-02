"""Versioned inputs and isolated native worker directories for REP-9B."""
import gzip
import hashlib
import json
import os
import shutil
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.append(str(REPO/"tools"))
sys.path.append(str(REPO/"engine/Capacity"))
import research_assets as assets
from workers import Workers

INDEX=json.loads((REPO/"experiments/m1-rep-9a/assets.json").read_bytes())
WORK=assets.resolve("experiment-logs/rep9b-v1")
BUILD=assets.resolve("engine-builds/rep9b-v1")
EXE=BUILD/"target/release/rep4a1.exe"
RESULT=REPO/"experiments/m1-rep-9b"

def read(path):
    with gzip.open(path,"rt",encoding="utf8") as f:return json.load(f)
def old(key):return read(assets.verify(INDEX["archived"][key]))
def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(dir=path.parent,prefix=path.name+".",suffix=".writing")
    os.close(fd)
    tmp=Path(name)
    try:
        with gzip.open(tmp,"wt",encoding="utf8",compresslevel=4) as f:
            json.dump(value,f,separators=(",",":"),allow_nan=False)
        tmp.replace(path)
    finally:tmp.unlink(missing_ok=True)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

@contextmanager
def pool(model,label,exe=EXE,n=8,work=None):
    parent=(WORK if work is None else work)/"workers"/label/model
    parent.mkdir(parents=True,exist_ok=True)
    outside=assets.resolve("experiment-logs/rep7b-outside-v1/rep5")
    assert assets.sha(outside/"capacity.bin")==json.loads((REPO/"experiments/m1-rep-7b1/recommended.json").read_bytes())["contract"]["outside"]
    os.environ["REP6B_OUTSIDE"]=str(outside)
    with tempfile.TemporaryDirectory(dir=parent,prefix="session-") as temp:
        work=Path(temp)
        for k,name in [("weights","capacity.bin"),("meta","capacity.json")]:
            shutil.copyfile(assets.verify(INDEX["models"][model][k]),work/name)
        w=Workers(exe,REPO/"experiments",work,n)
        try:
            w.publish()
            yield w
        finally:w.close()

def run(w,jobs):
    result=[r for d in w.collect(jobs) for r in json.loads((d/"episodes.json").read_bytes())]
    assert len(jobs)==len(result)
    for j,r in zip(jobs,result,strict=True):
        assert (j["seed"],j["rng"])==(r["seed"],r["rng"])
    return result

def fight(root,h,rng=None,sample=False,**flags):
    fields={k:root[k] for k in ("seed","prefix","boss","enc","act","floor","room")}
    return dict(fields,assist=root.get("assist",False),task="C",local=True,upgrade=True,prune=True,
                temperature=1.5,eval=True,sample=sample,rng=root["seed"] if rng is None else rng,
                pct=h,reward_version="rep9b-linear-v1",**flags)
