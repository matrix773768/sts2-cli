"""Resume an arm under the frozen REP-5 learning contract."""
import argparse
import copy
import json
import gzip
import msvcrt
import os
import random
import sys
import time
import numpy as np
from deploy import *
from model import TacticalHeads
from collect import collect,online_pool
from learning import update
from train_support import write_checkpoint
ARM=("R0","R1","R2","R3")

def learner(arm,parent):
    db,net,_,_=boot("B2")
    heads=TacticalHeads(net,arm)
    missing,unexpected=net.load_state_dict(parent["model"],strict=False)
    if unexpected or any(not k.startswith("memory.") for k in missing):raise ValueError("architecture mismatch")
    if "rep6" in parent and (missing or parent["rep6"]["arm"]!=arm):raise ValueError("arm identity")
    original=[p for k,p in net.named_parameters() if not k.startswith(("future.","readout.","memory."))]
    opt=torch.optim.Adam([{"params":original},{"params":[*net.future.parameters(),*net.readout.parameters()],"lr":1e-4}],lr=.0003)
    if "rep6" not in parent:opt.load_state_dict(parent["optimizer"])
    if arm!="R0":opt.add_param_group({"params":list(net.memory.parameters())})
    if "rep6" in parent:opt.load_state_dict(parent["optimizer"])
    ema={k:parent["ema"][k].cuda() if k in parent["ema"] else p.detach().clone() for k,p in net.named_parameters()}
    sd=parent["sd"].cuda()
    return db,heads,opt,ema,sd

def seal(arm):
    return dict(arm=arm,parent=SHA,native=file_hash(EXE),fixed=file_hash(online_pool.FIXED),
        source={p.name:file_hash(p) for p in [HERE/"model.py",HERE/"collect.py",HERE/"train.py",HERE/"deploy.py",
        HERE.parent/"RunLearning/learning.py",HERE.parent/"RunLearning/train_support.py"]})

def main(args):
    start=time.perf_counter()
    out=args.out.resolve()
    latest=out/"latest.pt"
    parent=torch.load(latest,map_location="cpu",weights_only=False) if latest.exists() else initial()
    contract=seal(args.arm)
    if latest.exists() and parent.get("rep6")!=contract:raise ValueError("resume seal")
    db,heads,opt,ema,sd=learner(args.arm,parent)
    mask=np.array([r[1] for r in db["rows"]])
    net=heads.net
    state=copy.deepcopy(parent["state"])
    if not latest.exists():state.update(step=0,elapsed=0.,best=None,last_first=None,bad=0)
    cumulative=state["elapsed"]
    rng=random.Random()
    rng.setstate(parent["rng"])
    torch.set_rng_state(parent["cpu_rng"])
    torch.cuda.set_rng_state(parent["cuda_rng"])
    fixed=json.loads(gzip.decompress(online_pool.FIXED.read_bytes()))["roots"]
    export(net,db,out,args.arm)
    if latest.exists() and file_hash(out/"capacity.bin")!=state["weights"]:raise ValueError("restored export")
    w=Workers(EXE,EXP.parent,out,4)
    def checkpoint(aliases):
        state["elapsed"]=cumulative+time.perf_counter()-start
        state["weights"]=file_hash(out/"capacity.bin")
        write_checkpoint(latest,dict(model=net.state_dict(),ema=ema,sd=sd,optimizer=opt.state_dict(),state=state,
            rng=rng.getstate(),cpu_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state(),rep6=contract),aliases)
    def develop():
        rows=evaluate(w,DEV,False,True,1.5)
        save(out/f"dev-{state['step']:06}.json",rows)
        rank=[sum(r["floor"] for r in rows),sum(r["status"]=="Victory" for r in rows),sum(r["act"]>=2 for r in rows)]
        better=state["best"] is None or rank>state["best"]
        if better:state["best"]=rank
        return better
    try:
        w.publish()
        if not latest.exists():
            develop()
            checkpoint(["start.pt","best.pt"])
        while state["step"]<args.updates:
            tick=time.perf_counter()
            data,record=collect(w,state,fixed,rng,mask,4096)
            record["collect_s"]=time.perf_counter()-tick
            t=time.perf_counter()
            record["ppo"]=update(heads,opt,data,sd,1.5)
            torch.cuda.synchronize()
            record["learn_s"]=time.perf_counter()-t
            t=time.perf_counter()
            with torch.no_grad():
                for k,p in net.named_parameters():ema[k].lerp_(p,.02)
            export(net,db,out,args.arm)
            w.publish()
            record["publish_s"]=time.perf_counter()-t
            state["step"]+=1
            i=state["step"]
            aliases=[]
            if i%12==0:
                aliases=[f"stage-{i:06}.pt"]
                if develop():aliases.append("best.pt")
            t=time.perf_counter()
            checkpoint(aliases)
            record.update(step=i,save_s=time.perf_counter()-t,wall_s=time.perf_counter()-tick)
            save(out/f"update-{i:06}.json",record)
            if i==args.interrupt_after:os._exit(75)
    except Exception as e:
        save(out/"fault.json",dict(step=state["step"],error=repr(e)))
        raise
    finally:w.close()
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("arm",choices=ARM)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--updates",type=int,required=True)
    p.add_argument("--interrupt-after",type=int)
    p.add_argument("--wall-seconds",type=float,required=True)
    p.add_argument("--worker",action="store_true",help=argparse.SUPPRESS)
    args=p.parse_args()
    args.out=args.out.resolve()
    if args.updates<0 or not 0<args.wall_seconds<float("inf"):p.error("invalid update or time limit")
    if not args.out.is_relative_to(WORK.resolve()):p.error("choose an independent REP-6 workspace")
    args.out.mkdir(exist_ok=True,parents=True)
    if not args.worker:
        sys.path.insert(0,str(HERE.parent/"Curriculum"))
        from night import launch
        sys.exit(launch(args,[],[sys.executable,"-B",__file__,*sys.argv[1:],"--worker"]))
    with (args.out/"writer.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        main(args)
