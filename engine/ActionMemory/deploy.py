import gzip
import hashlib
import io
import json
from pathlib import Path
from model import HERE,TacticalHeads,learning,torch
from learning import boot,Workers,EXP,DEV,run_jobs,read,save
from train_support import file_hash,evaluate
ROOT=HERE.parents[2]
WORK=ROOT/"rep6-work"
ENGINEERING=WORK/"accepted"
OUT=HERE.parents[1]/"experiments/m1-rep-6"
EXE=WORK/"target/release/rep4a1.exe"
START=HERE.parents[1]/"experiments/m1-rep-5/latest.pt.gz"
SHA="ccb7d89b83c0fd49242a6e32749f86d16961049d80d3bf93cdbf632b2069c73a"
def initial():
    b=gzip.decompress(START.read_bytes())
    if hashlib.sha256(b).hexdigest()!=SHA:raise ValueError("REP-5 start identity")
    return torch.load(io.BytesIO(b),map_location="cpu",weights_only=False)
def export(net,db,directory,arm,reads=2,write=True,strategic=False):
    net.export(directory,db)
    path=directory/"capacity.json"
    desc=read(path)
    desc.update(arm=arm,reads=reads,write=write,mask_strategy=strategic)
    save(path,desc)
def setup(label,dest,cp=None,reads=2,write=True):
    db,net,_,_=boot("B2")
    arm=label if label in ("R1","R2","R3") else "R0"
    if label=="REP4B":
        legacy=torch.load(ROOT/"rep4b1-work/ready-best/latest.pt",map_location="cpu",weights_only=False)
        net.load_state_dict(legacy["model"])
        heads=TacticalHeads(net,arm)
    else:
        cp=initial() if cp is None else cp
        heads=TacticalHeads(net,arm)
        net.load_state_dict(cp["ema"] | {k:v for k,v in cp["model"].items() if k not in cp["ema"]} if label=="EMA" else cp["model"])
    net.eval()
    export(net,db,dest,arm,reads,write,label=="R0-T")
    return db,heads
