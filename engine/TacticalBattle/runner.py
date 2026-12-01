"""Synchronous C-only learner. A wall cutoff can only expose an atomic complete update."""
import argparse
import copy
import msvcrt
import os
import random
import sys
import time
import numpy as np
from base import *
from roots import bank
from production import collect,learn
from train_support import write_checkpoint

def seal(arm):
    return dict(arm=arm,start=read(deploy.OUT/"checkpoints.json")["arm"][arm]["start"]["sha256"],
        native=file_hash(EXE),outside=file_hash(OUTSIDE/"capacity.bin"),roots=file_hash(OUT/"train-extra.json.gz"),
        fixed=file_hash(online_pool.FIXED),inputs={p.name:file_hash(p) for p in
        [HERE/f for f in ("base.py","production.py","runner.py","roots.py","local.rs","build_worker.py")]+[HERE.parent/"RunLearning/learning.py"]})

def run(args):
    directory=args.out
    latest=directory/"latest.pt"
    parent=torch.load(latest,map_location="cpu",weights_only=False) if latest.exists() else start(args.arm)
    contract=seal(args.arm)
    if latest.exists() and parent["rep6b"]!=contract:raise ValueError("resume contract")
    db,heads,opt,ema,sd=learner(args.arm,parent)
    state=copy.deepcopy(parent["state"])
    rng=random.Random();rng.setstate(parent["rng"])
    torch.set_rng_state(parent["cpu_rng"]);torch.cuda.set_rng_state(parent["cuda_rng"])
    groups=bank(state)
    mask=np.array([r[1] for r in db["rows"]])
    w=Workers(EXE,EXP.parent,directory,8)
    def checkpoint(aliases):
        write_checkpoint(latest,dict(model=heads.net.state_dict(),ema=ema,sd=sd,optimizer=opt.state_dict(),
            state=state,rng=rng.getstate(),cpu_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state(),rep6b=contract),aliases)
    try:
        publish(db,heads,directory)
        digest=file_hash(directory/"capacity.bin")
        if latest.exists() and digest!=state["weights"]:raise ValueError("restored weights")
        state["weights"]=digest
        if not latest.exists():
            state.update(step=0,elapsed=0.,best=None,last_first=None,bad=0)
            checkpoint(["start.pt"])
        w.publish()
        while state["step"]<args.updates:
            tick=time.perf_counter()
            batch,corpus,record=collect(w,groups,state,rng,mask)
            begin=time.perf_counter()
            record["rho"]=heads.rho
            record["ppo"]=learn(heads,opt,batch,sd,corpus,state["step"]==0)
            torch.cuda.synchronize()
            record["learn_s"]=time.perf_counter()-begin
            begin=time.perf_counter()
            with torch.no_grad():
                for k,p in heads.net.named_parameters():ema[k].lerp_(p,.02)
            state["step"]+=1
            step=state["step"]
            heads.phase_at(step)
            publish(db,heads,directory);w.publish()
            state["weights"]=file_hash(directory/"capacity.bin")
            record.update(step=step,next_rho=heads.rho,weights=state["weights"],publish_s=time.perf_counter()-begin)
            # Include evidence in the transaction, so logging interruption is recoverable.
            state["elapsed"]+=time.perf_counter()-tick
            state["last_update"]=record
            begin=time.perf_counter()
            checkpoint([f"stage-{step:06}.pt"] if step%12==0 else [])
            record.update(save_s=time.perf_counter()-begin,wall_s=time.perf_counter()-tick)
            save(directory/f"update-{step:06}.json",record)
            if step==args.interrupt_after:os._exit(75)
    finally:w.close()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("arm",choices=ARMS);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--updates",type=int,default=10000);p.add_argument("--interrupt-after",type=int)
    p.add_argument("--wall-seconds",type=float,required=True);p.add_argument("--worker",action="store_true")
    args=p.parse_args();args.out=args.out.resolve()
    if not args.out.is_relative_to(WORK.resolve()) or not 0<args.wall_seconds<float("inf"):p.error("invalid destination or budget")
    args.out.mkdir(parents=True,exist_ok=True)
    if not args.worker:
        sys.path.insert(0,str(HERE.parent/"Curriculum"))
        from night import launch
        sys.exit(launch(args,[],[sys.executable,"-B",__file__,*sys.argv[1:],"--worker"]))
    with (args.out/"writer.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        run(args)
