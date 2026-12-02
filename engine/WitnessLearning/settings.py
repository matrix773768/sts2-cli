"""Immutable inputs and independent output directories for REP-9C.0."""
import json
import os
import re
import sys
import gzip
import hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/"tools"))
import research_assets as assets

RUN_NAME=os.environ.get("REP9C0_RUN","rep9c0-v1")
if not re.fullmatch(r"rep9c0-[a-zA-Z0-9_-]+",RUN_NAME):
    raise ValueError("REP9C0_RUN must be a single rep9c0-* directory name")
RUN=assets.resolve("experiment-logs/"+RUN_NAME)
MODELS=assets.resolve("checkpoints/"+RUN_NAME)
CACHE=assets.resolve("tactical-labels/"+RUN_NAME)
LIB=assets.resolve("experiment-logs/rep9b1-production-v1")
RESULT=(REPO/"experiments/m1-rep-9c0") if RUN_NAME=="rep9c0-v1" else (RUN/"release")
for path in (RUN,MODELS,CACHE,RESULT):path.mkdir(parents=True,exist_ok=True)
PIN=json.loads((REPO/"experiments/m1-rep-7b1-final/checkpoints.json").read_bytes())["policies"]["latest"]
SEED=903001
def save(path,data):
    tmp=path.with_suffix(".writing")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8")
    tmp.replace(path)
def js(path):return json.loads(path.read_bytes())
def gz(path):
    with gzip.open(path,"rb") as f:return json.load(f)
def zipout(path,value):
    tmp=path.with_suffix(".writing")
    tmp.write_bytes(gzip.compress(json.dumps(value,separators=(",",":"),allow_nan=False).encode(),compresslevel=2,mtime=0))
    tmp.replace(path)
def stable(*x):return hashlib.sha256(json.dumps(x,separators=(",",":")).encode()).hexdigest()
