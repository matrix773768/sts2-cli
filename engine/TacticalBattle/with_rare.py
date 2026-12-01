"""Continue the same learner with an append-only, world-checked donor bank at update 13."""
import argparse
import msvcrt
import os
import shutil
import subprocess
import sys
import time
import runner
from base import *
from roots import bank,load
from train_support import root_key,write_checkpoint

def enriched(state):
    groups=bank(state)
    rr=load(OUT/"rare-qualified.json.gz")
    held={r["seed"] for r in load(OUT/"panel.json.gz")}
    existing={r["id"] for encs in groups.values() for rows in encs.values() for r in rows}
    seen=set()
    for r in rr:
        sig=(r["seed"],r["enc"],r["public_signature"])
        assert r["id"] not in existing and sig not in seen and r["seed"] not in held and r["boss"] in (3,4)
        existing.add(r["id"]);seen.add(sig)
        groups[root_key(r)][r["enc"]].append(r)
    return groups

def contract(arm):
    c=original(arm)
    return dict(c,rare_roots=file_hash(OUT/"rare-qualified.json.gz"),switch_after=13,
                extension=file_hash(HERE/"with_rare.py"),donor=file_hash(HERE/"rare.py"))

original=runner.seal

def worker(args):
    runner.bank=enriched
    runner.seal=contract
    with (args.out/"writer.lock").open("a+b") as f:
        msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        runner.run(args)

def prep(arm,dest):
    src=WORK/"formal"/arm/"latest.pt"
    cp=torch.load(src,map_location="cpu",weights_only=False)
    assert cp["state"]["step"]==13 and cp["rep6b"]==original(arm)
    cp["rep6b"]=contract(arm)
    cp["phase1_checkpoint"]=file_hash(src)
    # runner persists the same provenance in its sealed contract on every successor.
    dest.mkdir(exist_ok=True,parents=True)
    write_checkpoint(dest/"latest.pt",cp,["phase1.pt"])
    for p in src.parent.glob("stage-*.pt"):shutil.copyfile(p,dest/p.name)
    for p in src.parent.glob("update-*.json"):shutil.copyfile(p,dest/p.name)
    save(dest/"transition.json",dict(source=cp["phase1_checkpoint"],model=cp["state"]["weights"],step=13,
                                     exposures=sum(cp["state"]["exposures"].values()),contract=cp["rep6b"]))

def schedule():
    spec=read(OUT/"contract.json")
    for a in spec["order"]:
        src=WORK/"formal"/a
        dest=WORK/"qualified"/a
        if not (dest/"latest.pt").exists():prep(a,dest)
        prior=[read(p) for p in src.glob("invocation-*.json")]
        current=[read(p) for p in dest.glob("invocation-*.json")]
        if any(r["reason"]=="wall budget" for r in current):continue
        if not prior:raise ValueError("unaccounted phase one")
        used=sum(x["elapsed_s"] for x in prior+current)
        budget=spec["budget_per_arm_s"]-used
        if budget<=0:raise ValueError("exhausted wall budget")
        print("START",a,"remaining",round(budget,3),flush=True)
        sys.path.insert(0,str(HERE.parent/"Curriculum"))
        from night import launch
        args=argparse.Namespace(out=dest,wall_seconds=budget)
        code=launch(args,[],[sys.executable,"-B",__file__,"--worker",a])
        if code:raise SystemExit(code)
        print("END",a,flush=True)

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--worker":
        a=sys.argv[2]
        assert a in ARMS
        worker(argparse.Namespace(out=WORK/"qualified"/a,arm=a,updates=10000,interrupt_after=None))
    else:schedule()
