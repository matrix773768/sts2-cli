"""Run only the preregistered stages, retaining a local staged handoff."""
import ctypes
from datetime import datetime
import os
import subprocess
from time import sleep,time
import traceback

from night_portfolio_paths import HERE, OUT, RAW, REPO, cutoff, read, save
from night_portfolio_report import diagnosis,final
import guard

REQUIRED=0x80000001
CONTINUOUS=0x80000000


def guarded(label,module):
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(cutoff(label)).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    return guard.supervise(module,[])


def have_finished(module):
    paths=sorted((OUT/"jobs").glob(f"{module}-*.json"))
    if not paths:
        return False
    assert all(read(p)["active_after"]==0 for p in paths)
    return True


def commit():
    allow=[f.relative_to(REPO).as_posix() for f in sorted(HERE.glob("night_portfolio_*.py"))]
    allow += ["docs/m1-rep-15-portfolio-3-night-contract.md","docs/m1-rep-15-portfolio-3a-results.md",
              "docs/m1-rep-15-portfolio-3-night-results.md",OUT.relative_to(REPO).as_posix()]
    subprocess.run(["git","add","--",*allow],cwd=REPO,check=True)
    subprocess.run(["git","diff","--cached","--check","--",*allow],cwd=REPO,check=True)
    subprocess.run(["git","commit","--only","-m","Run PORTFOLIO-3 night study and archive matched value learning","--",*allow],
                   cwd=REPO,check=True)
    subprocess.run(["git","rev-parse","HEAD"],cwd=REPO,check=True)
    subprocess.run(["git","status","--short","--branch"],cwd=REPO,check=True)


def run():
    prevent_sleep=ctypes.windll.kernel32.SetThreadExecutionState(REQUIRED)
    state=dict(start=time(),stages={},keep_awake_accepted=bool(prevent_sleep))
    path=OUT/"campaign.json"
    save(path,state)
    try:
        while time()<cutoff("diagnosis")+55 and not have_finished("night_portfolio_diagnosis"):
            sleep(10)
        assert have_finished("night_portfolio_diagnosis"),"3A supervisor did not seal recovery"
        if not (OUT/"branch.json").exists():
            save(OUT/"branch.json",dict(path="STOP",reason="diagnosis reached deadline before freezing its branch"))
        branch=read(OUT/"branch.json")
        diagnosis()
        state["branch"]=branch
        save(path,state)
        print("3A frozen branch",branch.get("path"),flush=True)
        if branch["path"] in ("P","E") and time()+240<cutoff("production"):
            state["stages"]["3B"]=guarded("production","night_portfolio_production")
            save(path,state)
        prod=read(OUT/"training-production.json") if (OUT/"training-production.json").exists() else {}
        if state["stages"].get("3B") and not prod.get("fatal") and time()+180<cutoff("production"):
            state["requires_recovery"]="production exited before the absolute stop without a native stop receipt"
            raise RuntimeError(state["requires_recovery"])
        if prod.get("completed",0)>=16 and not prod.get("fatal") and time()+300<cutoff("evaluation"):
            state["stages"]["fit"]=guarded("evaluation","night_portfolio_fit")
            save(path,state)
            if state["stages"]["fit"] and time()+90<cutoff("evaluation"):
                state["requires_recovery"]="fit exited before the absolute stop"
                raise RuntimeError(state["requires_recovery"])
            if not state["stages"]["fit"] and (OUT/"fit-index.json").exists() and time()+240<cutoff("evaluation"):
                state["stages"]["evaluation"]=guarded("evaluation","night_portfolio_eval")
                save(path,state)
    except Exception:
        state["campaign_error"]=traceback.format_exc()
        save(path,state)
        print(state["campaign_error"],flush=True)
    try:
        if state.get("requires_recovery"):
            print("campaign preserved for recovery",flush=True)
            return
        if time()+10<cutoff("archive") and not (OUT/"archive.json").exists():
            final()
            status=guarded("archive","night_portfolio_archive")
            if status:
                print("archive Job exit",status,flush=True)
            else:
                from night_portfolio_archive import seal_reclaimed
                seal_reclaimed()
        if (OUT/"archive.json").exists() and time()+8<cutoff("deadline"):
            commit()
    finally:
        ctypes.windll.kernel32.SetThreadExecutionState(CONTINUOUS)


if __name__=="__main__":
    run()
