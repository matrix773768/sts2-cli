"""REP-7B.1 night entry with frozen inputs, two development records and a paced course."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "TacticalLearning"))
from run import curricula
from contract import EXE, OUT, REPO, assets
sys.path.insert(0, str(HERE.parent / "TacticalLearning"))
from evaluate import archived_jobs, battles
from checkpoint import Session, directory, writer
from course import groups_for, capacity
from pacing import make_plan, PacedDraw
from policy import base, torch, update, KEEP, publish
from production import collect
from supervision import Bank, JoinedLoss, assess
from verify_index import source_hash, sources, verify
from warm import score

RESULT = OUT.parent / "m1-rep-7b1"
INDEX = RESULT / "recommended.json"
HORIZON = 28800


def fingerprint():
    pins = sources()
    paths = list(HERE.glob("*.py"))
    paths += [REPO/path for path in ("engine/Cuda/rollout.py", "engine/Capacity/packed.py",
              "engine/Capacity/capacity.py", "engine/Capacity/workers.py", "engine/ActionMemory/model.py",
              "engine/RunLearning/train_support.py", "engine/Curriculum/session.py", "tools/research_assets.py")]
    pins["night"] = {p.relative_to(REPO).as_posix(): source_hash(p) for p in sorted(paths)}
    return pins


def verified_index():
    r = base.read(INDEX)
    if base.read(RESULT/"implementation.json") != fingerprint() or assets.sha(RESULT/"implementation.json") != r["implementation_sha256"]:
        raise ValueError("training implementation has changed")
    if r["file"] != base.read(OUT/"recommended.json")["file"]:
        raise ValueError("changed update-36 parent")
    return r


def evaluate_dev(s, w, banks, jobs):
    result = {m: assess(s.h, b, m) for m,b in banks.items()}
    combat = battles(w, jobs)
    point = dict(update=s.steps, wins=combat["wins"], mean_hp=combat["mean_hp"],
                 fights=len(jobs), score=score(result), metrics=result)
    # The full development panel is identical for every comparison, including the start.
    ranks = dict(mechanism=[-point["score"]], combat=[point["wins"], point["mean_hp"]])
    best = s.state.setdefault("night_best", {})
    for key, rank in ranks.items():
        if key not in best or rank > best[key]["rank"]:
            best[key] = dict(update=s.steps, rank=rank)
    s.best = -best["mechanism"]["rank"][0]
    return point


def archive(s, point, initial=False, milestones=()):
    # Latest is atomic. On restart, finish aliases and the curve point from its saved journal.
    import os
    import shutil
    folder=s.folder
    names=[key+"-best.pt" for key,rec in s.state["night_best"].items() if rec["update"]==s.steps]
    if initial:
        names.append("start.pt")
    if s.steps%512==0 or s.steps in milestones:
        names.append(f"milestone-{s.steps}.pt")
    for name in names:
        scratch=folder/(name+".copying")
        shutil.copyfile(folder/"latest.pt",scratch)
        os.replace(scratch,folder/name)
    if point is not None:
        dest=folder/f"dev-{s.steps:06}.json"
        scratch=dest.with_suffix(".writing")
        base.save(scratch,point)
        os.replace(scratch,dest)


def train(a):
    r=verified_index()
    folder=directory(a.name)
    with writer(folder):
        latest=folder/"latest.pt"
        if not a.resume and latest.exists():
            raise FileExistsError(latest)
        begin=time.perf_counter()
        s=Session(folder,latest if a.resume else assets.verify(r["file"]))
        identity=assets.sha(INDEX)
        seal=curricula(True, True)
        groups=groups_for(s.state, extension=True, final_bank=True)
        stock=capacity(groups,s.state)
        if a.resume:
            if s.state.get("night_index")!=identity or s.state["rep7b_course"]!=seal:
                raise ValueError("resume requires the checkpoint's index and course")
            archive(s,s.state["night_point"],initial=s.steps==36)
        else:
            s.state.update(night_index=identity, rep7b_course=seal,run_elapsed=0.,
                           rep7b_implementation=assets.sha(RESULT/"implementation.json"))
            pace=r["pacing"]
            s.state["rep7b_pacing"]=make_plan(stock,s.state["success"],HORIZON,pace["episodes_per_s"],pace["seconds_per_update"])
            base.save(folder/"contract.json",dict(index=identity,course=seal,stock=stock,plan=s.state["rep7b_pacing"]))
        initial=s.steps
        elapsed=s.state["run_elapsed"]
        mask=np.array([row[1] for row in s.db["rows"]])
        h=s.h
        h.phase_at(s.state["step"])
        if h.rho!=0:
            raise ValueError("expected frozen R3 phase")
        search=Bank("train","search",mask)
        banks={m:Bank("dev",m,mask) for m in ("observed","search","practice")}
        jobs=archived_jobs("dev")
        w=base.Workers(EXE,base.EXP.parent,folder,8)
        try:
            w.publish()
            if not a.resume:
                s.state["night_point"]=evaluate_dev(s,w,banks,jobs)
                s.state["run_elapsed"]=time.perf_counter()-begin
                s.save()
                archive(s,s.state["night_point"],initial=True)
            while s.steps-initial<a.updates and elapsed+time.perf_counter()-begin<a.seconds:
                tick=time.perf_counter()
                generation=s.state["weights"]
                batch,corpus,rec=collect(w,groups,s.state,s.rng,mask,observed=True,draw_factory=PacedDraw)
                if len(batch)!=4096 or any(row[9]!="C" for row in batch):
                    raise ValueError("on-policy scope")
                obj=JoinedLoss(batch,search,s.aux_rng,s.steps==initial)
                ppo=update(h,s.opt,batch,s.sd,1.5,corpus=corpus,candidate_loss=obj,future_slots=KEEP)
                torch.cuda.synchronize()
                del corpus
                s.ema_step()
                s.steps+=1
                s.state["step"]+=1
                s.state["rep7b_pacing"]["completed"]+=1
                h.phase_at(s.state["step"])
                publish(s.db,h,folder)
                w.publish()
                report=dict(update=s.steps,generation=generation,weights=assets.sha(folder/"capacity.bin"),ppo=ppo,
                            effective=len(batch),executed=rec["executed"],episodes=len(rec["episodes"]),
                            strata=Counter(row[2] for row in rec["episodes"]),gradient=obj.grads,
                            rollout_sha256=hashlib.sha256(json.dumps(rec["episodes"],separators=(",",":")).encode()).hexdigest())
                due=s.steps%64==0 or s.steps-initial==a.updates or elapsed+time.perf_counter()-begin>=a.seconds
                point=evaluate_dev(s,w,banks,jobs) if due else None
                s.state["night_point"]=point
                s.state["last_update"]=report
                s.state["run_elapsed"]=elapsed+time.perf_counter()-begin
                s.save()
                archive(s,point,milestones=a.milestones)
                report["wall"]=time.perf_counter()-tick
                base.save(folder/f"update-{s.steps:06}.json",report)
                print(s.steps,round(report["wall"],2),ppo["parity"],flush=True)
        finally:
            w.close()
        base.save(folder/"completion.json",dict(start=initial,end=s.steps,wall=elapsed+time.perf_counter()-begin,
                  latest=s.index()|dict(frozen_commit=r["freeze"], version="REP-7B.1"),best={key:assets.entry(folder/(key+"-best.pt"))|rec for key,rec in s.state["night_best"].items()}))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("name",nargs="?")
    p.add_argument("--verify",action="store_true")
    p.add_argument("--resume",action="store_true")
    p.add_argument("--milestones",type=int,nargs="*",default=[])
    p.add_argument("--updates",type=int,default=10**7)
    p.add_argument("--seconds",type=float,default=HORIZON)
    a=p.parse_args()
    if a.verify:
        verified_index()
        print(json.dumps(verify(INDEX)))
    elif not a.name or a.updates<=0 or not 0<a.seconds<=HORIZON:
        p.error("specify a run name and positive budgets within the night horizon")
    else:
        train(a)
