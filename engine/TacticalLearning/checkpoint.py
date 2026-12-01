"""Atomic local checkpoints. Each new run inherits its exact parent's optimizer and curriculum."""
import copy
import json
import msvcrt
import os
import random
from contextlib import contextmanager
from contract import OUT,HERE,EXE,assets
from policy import PARENT,base,torch,setup,publish
from train_support import write_checkpoint

VERSION="REP-7B/v1"

def launch_commands():
    python = "& ../rep3e-build/venv/Scripts/python.exe"
    runner = f"{python} engine/TacticalLearning/run.py rep7b-night-01"
    flags = "--expanded --final-bank --paced --seconds 28800"
    return {
        "implementation": "experiments/m1-rep-7b/implementation.json",
        "source_commit_lookup": "git log -1 --format=%H --diff-filter=A -- experiments/m1-rep-7b/implementation.json",
        "rep6b_r3_archive": "experiments/m1-rep-6b/" + PARENT["file"],
        "rep6b_r3_archive_sha256": PARENT["gzip"],
        "verify_command": f"{python} engine/TacticalLearning/verify_index.py experiments/m1-rep-7b/recommended.json",
        "start_command": f"{runner} --index recommended.json {flags}",
        "resume_command": f"{runner} --resume {flags}",
    }
def seal():
    return dict(version=VERSION,outside=assets.sha(base.OUTSIDE/"capacity.bin"),native=assets.sha(EXE),
                parent=PARENT["raw"],inputs={n:assets.sha(OUT/n) for n in ("packed.json","practice.json","library.json","witness.json")})

def directory(name):
    if not name or not all(c.isalnum() or c in "-_" for c in name):raise ValueError("invalid experiment id")
    return assets.resolve("checkpoints/"+name)
@contextmanager
def writer(path):
    path.mkdir(parents=True,exist_ok=True)
    with (path/"writer.lock").open("a+b") as f:
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        yield

def read_checkpoint(path):
    return torch.load(path,map_location="cpu",weights_only=False)

class Session:
    def __init__(self,folder,source=None):
        self.folder=folder
        cp=read_checkpoint(source) if source else None
        self.contract=seal()
        if cp and cp["rep7b"]!=self.contract:raise ValueError("checkpoint lineage or data mismatch")
        self.db,self.h,self.opt,self.ema,self.sd,original=setup(cp)
        state=cp or original
        self.state=copy.deepcopy(state["state"])
        self.steps=cp["ppo_steps"] if cp else 0;self.warm=cp["aux_steps"] if cp else 0
        self.rng=random.Random();self.rng.setstate(state["rng"])
        self.aux_rng=random.Random(754883)
        if cp:self.aux_rng.setstate(cp["aux_rng"])
        torch.set_rng_state(state["cpu_rng"]);torch.cuda.set_rng_state(state["cuda_rng"])
        self.parent_hash=assets.sha(source) if source else PARENT["raw"]
        self.parent_id=source.parent.name+"/"+source.name if source else "REP-6B/R3/latest"
        if cp and source.parent==folder:
            self.parent_id=cp["parent_id"];self.parent_hash=cp["parent_sha256"]
        self.best=cp.get("dev_best") if cp else None
        publish(self.db,self.h,folder)
        if cp and self.state["weights"]!=assets.sha(folder/"capacity.bin"):raise ValueError("native restore mismatch")
    @torch.no_grad()
    def ema_step(self):
        for k,p in self.h.net.named_parameters():self.ema[k].lerp_(p,.02)
    def save(self,aliases=()):
        self.state["weights"]=assets.sha(self.folder/"capacity.bin")
        payload=dict(rep7b=self.contract,model=self.h.net.state_dict(),optimizer=self.opt.state_dict(),sd=self.sd,
                     state=self.state,ema=self.ema,cpu_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state(),
                     rng=self.rng.getstate(),aux_rng=self.aux_rng.getstate(),aux_steps=self.warm,ppo_steps=self.steps,
                     dev_best=self.best,parent_sha256=self.parent_hash,parent_id=self.parent_id)
        write_checkpoint(self.folder/"latest.pt",payload,aliases)
    def index(self,name="latest.pt"):
        return dict(**assets.entry(self.folder/name),id=self.folder.name+"/"+name,parent=self.parent_id,parent_sha256=self.parent_hash,
                    frozen_commit="035bd9dc40a1ce1f8b3609cf8bf5aab0f80a7e5c",version=VERSION,model="R3 final Query + direct_num 72x64 + tactical 14",
                    parent_rep6b_decisions=301*4096,rep7b_decisions=self.steps*4096,cumulative_rep6b_7b_decisions=(301+self.steps)*4096,
                    auxiliary_updates=self.warm)
