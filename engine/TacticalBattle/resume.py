"""Explicitly budgeted continuation from an independently restored research checkpoint."""
import argparse
import copy
import msvcrt
import sys
from base import *
import runner
from train_support import write_checkpoint
from with_rare import worker,contract

def continue_restored(a):
    path=a.out/"latest.pt"
    cp=torch.load(path,map_location="cpu",weights_only=False)
    if cp["rep6b"]==runner.seal(a.arm):
        if cp["state"]["step"]>13:raise ValueError("unexpected first-stage checkpoint")
        with (a.out/"writer.lock").open("a+b") as lock:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            early=copy.copy(a)
            early.updates=min(13,a.updates)
            runner.run(early)
            if a.updates<=13:return
            cp=torch.load(path,map_location="cpu",weights_only=False)
            if cp["state"]["step"]!=13:raise ValueError("stage boundary")
            cp["phase1_checkpoint"]=file_hash(path)
            cp["rep6b"]=contract(a.arm)
            write_checkpoint(path,cp,["phase1.pt"])
    worker(a)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("arm",choices=ARMS);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--updates",type=int,required=True);p.add_argument("--wall-seconds",type=float,required=True)
    p.add_argument("--worker",action="store_true");a=p.parse_args()
    a.out=a.out.resolve();a.interrupt_after=None
    if not a.out.is_relative_to(WORK) or not (a.out/"latest.pt").is_file() or not 0<a.wall_seconds<float("inf"):
        p.error("restore an independent checkpoint and supply a positive finite wall budget")
    if any(a.out.is_relative_to(WORK/name) for name in ("formal","qualified","engineering","confirm")):
        p.error("choose an independent continuation directory")
    if a.worker:continue_restored(a)
    else:
        sys.path.insert(0,str(HERE.parent/"Curriculum"))
        from night import launch
        sys.exit(launch(a,[],[sys.executable,"-B",__file__,*sys.argv[1:],"--worker"]))
