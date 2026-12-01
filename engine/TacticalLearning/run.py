"""C-only PPO. Prefix trees are visible only to the auxiliary minibatch."""
import argparse
import hashlib
import json
import math
import os
import time
from collections import Counter
from pathlib import Path
import numpy as np
from contract import EXE,OUT,REPO,assets
from checkpoint import Session,directory,writer
from course import groups_for,capacity
from pacing import make_plan,PacedDraw
from roots import Draw
from policy import KEEP,base,torch,update,publish
from production import collect
from supervision import Bank,JoinedLoss,assess
from warm import score
from train_support import root_key
from verify_index import sources

def curricula(expanded,final_bank):
    paths=[OUT/"course.json",base.OUT/"rare-qualified.json.gz",base.OUT/"train-extra.json.gz",base.online_pool.FIXED]
    if expanded:paths.append(OUT/"course-extension.json")
    if final_bank:paths.append(OUT/"course-final.json")
    return {p.name:assets.sha(p) for p in paths}

def run(args):
    implementation = OUT / "implementation.json"
    if args.index == "recommended.json" and not args.source:
        if base.read(implementation) != sources():
            raise ValueError("the research implementation differs from the recommended checkpoint index")
    folder=directory(args.name)
    with writer(folder):
        latest=folder/"latest.pt"
        if args.resume:
            if not latest.is_file():raise FileNotFoundError(latest)
            src=latest
        else:
            if latest.exists():raise FileExistsError(latest)
            if args.source:src=assets.resolve(args.source)
            else:src=assets.verify(base.read(OUT/args.index)["file"])
            if not src.is_file():raise FileNotFoundError(src)
        start=time.perf_counter()
        s=Session(folder,src)
        if implementation.is_file():
            identity = assets.sha(implementation)
            if args.resume and s.state.get("rep7b_implementation", identity) != identity:
                raise ValueError("restore with the checkpoint's original implementation")
            s.state["rep7b_implementation"] = identity
        seal=curricula(args.expanded,args.final_bank)
        if args.resume and s.state["rep7b_course"]!=seal:raise ValueError("curriculum changed")
        s.state["rep7b_course"]=seal
        previous=s.state.get("run_elapsed",0) if args.resume else 0.
        initial_steps=s.steps
        s.state["run_elapsed"]=previous
        mask=np.array([r[1] for r in s.db["rows"]]);h=s.h
        h.phase_at(s.state["step"]);assert h.rho==0
        g=groups_for(s.state,extension=args.expanded,final_bank=args.final_bank)
        if args.resume and bool(s.state.get("rep7b_pacing"))!=args.paced:
            raise ValueError("resume must use the original exposure schedule")
        if not args.resume:
            s.state.pop("rep7b_pacing",None)
        if args.paced:
            horizon=args.pace_horizon or args.seconds
            if not args.resume:
                pilot=base.read(OUT/"pilot.json")
                s.state["rep7b_pacing"]=make_plan(capacity(g,s.state),s.state["success"],horizon,
                                                  pilot["episodes_per_s"],pilot["seconds_per_update"])
            elif s.state["rep7b_pacing"]["seconds"]!=horizon:
                raise ValueError("restore the same exposure horizon for a paced run")
        aux=Bank("train","search",mask);dev={m:Bank("dev",m,mask) for m in ("observed","search","practice")}
        if not args.resume:
            s.save(["start.pt","best.pt"])
            base.save(folder/"contract.json",dict(parent=s.parent_id,hash=s.parent_hash,rep7b=s.contract,curriculum=seal,
                                                  pacing=s.state.get("rep7b_pacing"),roots=capacity(g,s.state)))
        w=base.Workers(EXE,base.EXP.parent,folder,8)
        try:
            w.publish()
            while s.steps-initial_steps<args.updates and previous+time.perf_counter()-start<args.seconds:
                tick=time.perf_counter()
                generation=s.state["weights"]
                batch,corpus,record=collect(w,g,s.state,s.rng,mask,observed=True,draw_factory=PacedDraw if args.paced else Draw)
                if len(batch)!=4096 or any(row[9]!="C" for row in batch):raise ValueError("on-policy scope")
                begin=time.perf_counter()
                obj=JoinedLoss(batch,aux,s.aux_rng,s.steps==initial_steps)
                metrics=update(h,s.opt,batch,s.sd,1.5,corpus=corpus,candidate_loss=obj,future_slots=KEEP)
                torch.cuda.synchronize()
                learn=time.perf_counter()-begin;s.ema_step()
                s.state["step"]+=1;s.steps+=1
                if args.paced:s.state["rep7b_pacing"]["completed"]+=1
                h.phase_at(s.state["step"]);publish(s.db,h,folder);w.publish()
                del corpus
                report=dict(update=s.steps,collection=record["collect_s"],preprocess_tail=record["prep_tail_s"],worker=record["worker_s"],
                            executed=record["executed"],effective=4096,episodes=len(record["episodes"]),learn=learn,
                            strata=Counter(r[2] for r in record["episodes"]),generation=generation,weights=assets.sha(folder/"capacity.bin"),
                            rollout_sha256=hashlib.sha256(json.dumps(record["episodes"],separators=(",",":")).encode()).hexdigest(),
                            ppo=metrics,gradient=obj.grads,observed_status=Counter(str(x[12][0]) for x in batch),
                            observed_known=np.sum([x[12][1]!=-999 for x in batch],axis=0).tolist())
                aliases=[]
                if s.steps in args.milestones or s.steps==1 or s.steps%512==0:aliases.append(f"milestone-{s.steps}.pt")
                if s.steps%args.dev_every==0 or s.steps-initial_steps==args.updates:
                    values={m:assess(h,b,m) for m,b in dev.items()};rank=score(values)
                    report["dev"]=dict(score=rank,metrics=values)
                    if s.best is None or rank<s.best:
                        s.best=rank;aliases.append("best.pt")
                s.state["run_elapsed"]=previous+time.perf_counter()-start
                s.state["last_update"]=report
                s.save(aliases)
                report["wall"]=time.perf_counter()-tick
                base.save(folder/f"update-{s.steps:06}.json",report)
                print(s.steps,round(report["wall"],2),metrics["parity"],flush=True)
        finally:w.close()
        base.save(folder/"completion.json",dict(latest=s.index(),start=initial_steps,end=s.steps,wall=previous+time.perf_counter()-start,course=seal))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("name");p.add_argument("--source")
    p.add_argument("--index",default="recommended.json");p.add_argument("--resume",action="store_true")
    p.add_argument("--seconds",type=float,required=True);p.add_argument("--updates",type=int,default=10000000)
    p.add_argument("--dev-every",type=int,default=64);p.add_argument("--expanded",action="store_true");p.add_argument("--paced",action="store_true")
    p.add_argument("--pace-horizon",type=float);p.add_argument("--milestones",nargs="*",type=int,default=[])
    p.add_argument("--final-bank",action="store_true")
    a=p.parse_args()
    if min(a.seconds,a.updates,a.dev_every)<=0 or not math.isfinite(a.seconds):p.error("positive finite budget required")
    if a.final_bank and not a.expanded:p.error("final Boss entrances require the expanded curriculum")
    run(a)
