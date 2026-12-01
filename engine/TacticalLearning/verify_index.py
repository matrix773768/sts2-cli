"""Verify the external index and native export without advancing the learner."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from checkpoint import Session,read_checkpoint,seal
from contract import EXE,HERE,OUT,ROOT,REPO,assets
from policy import base

def source_hash(path):return hashlib.sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
def sources():
    local=list(HERE.glob("*.py"))+list(HERE.glob("*.rs"))
    local+=[HERE.parent/"RunLearning/learning.py"]+[HERE.parent/"TacticalBattle"/n for n in ("base.py","production.py","roots.py","with_rare.py")]
    checkout=ROOT/"rep6b-work/engine"
    native=[checkout/n for n in ("Cargo.toml","src/bin/collect.rs","src/bin/battle_local.rs","src/environment.rs","src/capacity/model.rs","src/capacity/action_memory.rs","src/capacity/input.rs","src/rep3_witness.rs")]
    return dict(repository={p.relative_to(REPO).as_posix():source_hash(p) for p in sorted(local)},pinned_engine={p.relative_to(ROOT).as_posix():source_hash(p) for p in native})
def verify(index):
    r=base.read(index);src=assets.verify(r["file"]);cp=read_checkpoint(src)
    assert cp["rep7b"]==seal() and cp["ppo_steps"]==r["ppo"] and cp["aux_steps"]==r["warm"]
    pins=base.read(OUT/"implementation.json");assert sources()==pins
    logdir=assets.resolve("experiment-logs/rep7b-restore");logdir.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=logdir) as dest:
        s=Session(Path(dest),src)
        assert assets.sha(Path(dest)/"capacity.bin")==cp["state"]["weights"]
    return dict(id=r["file"]["path"],model=cp["state"]["weights"],ppo=cp["ppo_steps"],optimizer_states=len(cp["optimizer"]["state"]),
                ema=len(cp["ema"]),source_files=sum(len(group) for group in pins.values()))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("index",type=Path);a=p.parse_args()
    print(json.dumps(verify(a.index)))
