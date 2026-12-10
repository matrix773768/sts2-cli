"""Carry the verified fixed-dose campaign through the eight-hour clock."""
from argparse import ArgumentParser
from datetime import datetime, timedelta
from pathlib import Path
import subprocess
import sys
from time import sleep

from r1_entry import LOCAL, REPO, ROOT, clock, pin, read, save
from r1_progress import run_inventory

CPU = Path(sys.executable)
GPU = REPO.parent/"rep3e-build/venv/Scripts/python.exe"
ENTRY = Path(__file__).with_name("r1_entry.py")
STATE = ROOT/"campaign.json"
HARD = None
STAGES = []


def now():
    return datetime.now(LOCAL)


def seconds_left(cutoff):
    return (cutoff-now()).total_seconds()


def snapshot(state, **details):
    previous=read(STATE) if STATE.is_file() else {}
    previous.update(status=state,time=now().isoformat(),stages=STAGES,**details)
    save(STATE,previous)
    print(state,details,flush=True)


def run_stage(name,module,*args,minutes,boundary="hard",gpu=False,allow_incomplete=False):
    dest=ROOT/name
    assert not dest.exists(), dest
    binary=GPU if gpu else CPU
    command=[str(binary),str(ENTRY),name,module,"--minutes",f"{minutes:.2f}",
             "--boundary",boundary,"--",*list(map(str,args))]
    started=now()
    snapshot("running",current=name,stage_args=command[3:],time_left_s=seconds_left(HARD))
    completed=subprocess.run(command,cwd=REPO)
    row=dict(id=name,module=module,started=started.isoformat(),stopped=now().isoformat(),exit=completed.returncode)
    manifest=dest/"result.json"
    if manifest.is_file():
        row["result"]=pin(manifest)
    jobs=[read(p) for p in (dest/"jobs").glob("*.json")]
    assert jobs and all(j["active_after"]==0 for j in jobs),(name,"workers")
    STAGES.append(row)
    status=read(manifest) if manifest.is_file() and not completed.returncode else None
    if status is None and not allow_incomplete:
        raise RuntimeError(f"No settled output from {name} (exit {completed.returncode})")
    return status


def wait_primary(name,midpoint):
    record=ROOT/name
    snapshot("awaiting_primary",current=name)
    midpoint_done=False
    while not any((record/"jobs").glob("*.json")):
        if not midpoint_done and now()>=midpoint:
            counts=run_inventory(name)
            minutes=(HARD-now()).total_seconds()/60
            snapshot("midpoint_checkpoint",current=name,rolling=counts["windows"],
                     settled=counts["settled"],labels=counts["role_labels"],left_minutes=minutes)
            run_stage("midpoint-v1","r1_progress",name,"--midpoint",minutes=6)
            midpoint_done=True
        if seconds_left(HARD)<45*60:
            raise RuntimeError("Primary Job crossed the reserved validation window")
        sleep(12)
    primary=run_inventory(name)
    assert primary["active_after"] and not any(primary["active_after"])
    STAGES.append(dict(id=name,status="drained",stats=primary))
    if not midpoint_done and now()>=midpoint and seconds_left(HARD)>45*60:
        run_stage("midpoint-v1","r1_progress",name,"--midpoint",minutes=6)
    return primary,midpoint_done


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("production")
    cli.add_argument("--pilot",default="pilot-v2")
    cli.add_argument("--wire",default="wire-v1")
    cli.add_argument("--gradient",default="gradient-v2")
    cli.add_argument("--identity",default="identity-v1")
    cli.add_argument("--workers",type=int,default=12)
    args=cli.parse_args()
    global HARD
    bounds=clock()
    HARD=datetime.fromisoformat(bounds["hard"])
    assert not STATE.exists()
    assert read(ROOT/args.gradient/"result.json")["passed"]
    assert read(ROOT/args.identity/"result.json")["passed"]
    devices=[p for p in (CPU,GPU) if p.exists()]
    assert len(devices)==2
    mid=datetime.fromisoformat(bounds["midpoint"])
    primary,midpoint_done=wait_primary(args.production,mid)
    previous=["pilot-v1",args.pilot,args.production]
    if primary["menus"].get("dev/True",0)<48:
        run_stage("dev-reserves-v1","r1_native","plan-v1","dev","--reserves","--workers",args.workers,
                  "--prior",*previous,minutes=24,boundary="production_end",allow_incomplete=True)
        previous.append("dev-reserves-v1")
    good_rates=[primary["rate"],primary["windows"]["60"]["per_second"],primary["windows"]["30"]["per_second"]]
    # Confirmation is left a conservative throughput discount and closure time.
    measured=max(1.0,min(good_rates[0],max(good_rates[1:])))
    confirm_floor=max(2.5,.82*measured)
    confirm_nominal=40960/confirm_floor
    reserve=confirm_nominal+62*60
    cap=min(HARD-timedelta(seconds=reserve),datetime.fromisoformat(bounds["production_end"])-timedelta(minutes=15))
    stage2_seconds=seconds_left(cap)
    stage2_count=min(1022,int(max(0,stage2_seconds-120)*max(2.,.82*measured)/48))
    stage3_count=0
    snapshot("dose_decision",measured_FULL_s=measured,confirm_floor=confirm_floor,
             confirmation_reserved_min=confirm_nominal/60,extra_production_until=cap.isoformat(),train2=stage2_count)
    if stage2_count>=24 and stage2_seconds>240:
        extra=run_stage("production-round2-v1","r1_native","plan-v1","train2","--workers",args.workers,
                        "--limit",stage2_count,minutes=stage2_seconds/60,boundary="production_end",allow_incomplete=True)
        previous.append("production-round2-v1")
        if extra and extra["valid"]>=1010:
            available=seconds_left(cap)
            stage3_count=min(1022,int(max(0,available-120)*max(2.,.82*measured)/32))
            if stage3_count>=24 and available>240:
                run_stage("production-round3-v1","r1_native","plan-v1","train3","--workers",args.workers,
                          "--limit",stage3_count,minutes=available/60,boundary="production_end",allow_incomplete=True)
                previous.append("production-round3-v1")
    if not midpoint_done and now()>=mid-timedelta(minutes=5) and now()<=mid+timedelta(minutes=7):
        sources=[args.production,*[p for p in previous if p.startswith("production-round")]]
        run_stage("midpoint-v1","r1_progress",*sources,"--midpoint",minutes=6)
    train=run_stage("train-packed-v1","r1_pack","plan-v1","train",*previous,minutes=16)
    dev=run_stage("dev-packed-v1","r1_pack","plan-v1","dev",*previous,minutes=9)
    assert train["valid"]==1022 and dev["valid"]>=24
    fit=run_stage("weights-v1","r1_model","train-packed-v1","--dev","dev-packed-v1","--steps",4096,
                  minutes=26,boundary="fit_latest",gpu=True)
    assert fit["frozen"]
    # The chosen checkpoint and exact deployment rule are sealed before confirmation starts.
    run_stage("dev-eval-v1","r1_eval","weights-v1","dev-packed-v1",minutes=10)
    confirm_cut=datetime.fromisoformat(bounds["confirm_end"])
    run_stage("confirm-v1","r1_native","plan-v1","confirm","--workers",args.workers,"--seal","weights-v1",
              minutes=max(1.,seconds_left(confirm_cut)/60-4),boundary="confirm_end",allow_incomplete=True)
    confirm=run_inventory("confirm-v1")
    names=["confirm-v1"]
    if confirm["menus"].get("confirm/True",0)<64 and seconds_left(confirm_cut)>6*60:
        run_stage("confirm-reserves-v1","r1_native","plan-v1","confirm","--workers",args.workers,
             "--seal","weights-v1","--reserves","--prior","confirm-v1",minutes=max(1.,seconds_left(confirm_cut)/60-3),
             boundary="confirm_end",allow_incomplete=True)
        names.append("confirm-reserves-v1")
    if confirm["menus"].get("confirm/True",0) or len(names)>1:
        run_stage("confirm-packed-v1","r1_pack","plan-v1","confirm",*names,minutes=8)
        summarized=run_stage("confirm-eval-v1","r1_eval","weights-v1","confirm-packed-v1",minutes=9)
    else:
        snapshot("unresolved_confirmation",current=None,reason="no complete confirmation menu",planned_round2=stage2_count)
        return
    if summarized["admission"]!="eligible":
        snapshot("research_complete",current=None,natural="not_launched",reason=summarized["admission"],
                 planned_round2=stage2_count,planned_round3=stage3_count)
        return
    if seconds_left(HARD)<13*60:
        snapshot("research_complete",current=None,natural="not_launched",reason="time_left_for_safe_archive",
                 planned_round2=stage2_count,planned_round3=stage3_count)
        return
    smoke=run_stage("smoke-v1","r1_play","smoke",args.wire,"--weights","weights-v1","--workers",4,minutes=5,
                    allow_incomplete=True)
    if not smoke or not smoke["passed"]:
        snapshot("research_complete",current=None,natural="not_launched",reason="engineering_smoke",
                 planned_round2=stage2_count,planned_round3=stage3_count)
        return
    result=run_stage("natural-v1","r1_play","natural",args.wire,"--weights","weights-v1",
                     "--evaluation","confirm-eval-v1","--smoke","smoke-v1","--workers",args.workers,
                     minutes=max(1.,seconds_left(HARD)/60-7),allow_incomplete=True)
    snapshot("research_complete",current=None,natural="finished" if result else "partial",
             planned_round2=stage2_count,planned_round3=stage3_count)


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        snapshot("with_unresolved_stage",error=repr(exc))
        raise
