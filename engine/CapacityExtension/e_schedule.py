"""Run the authorized phases in priority order with one Windows Job per phase."""
import ctypes
from datetime import datetime
import os
from pathlib import Path
import subprocess
import sys
from time import time

from e_paths import CUDA,FIRST,HERE,MODE,OUT,RAW,REPO,cutoff,open_budget,primary_archived,read,save,seal

CONTINUOUS=0x80000000
SYSTEM_REQUIRED=1


def command(stage,*args,group="first",gpu=False):
    env=dict(os.environ,CAPACITY1E_RUN=group)
    import orjson
    env["TEMP2B_COMPAT_SITE"]=str(Path(orjson.__file__).parent.parent)
    call=[str(CUDA) if gpu else sys.executable,"-X","utf8",str(HERE/"e_job.py"),stage,*map(str,args)]
    log=RAW/"scheduler"/f"{group}-{stage}-{int(time())}.log"
    log.parent.mkdir(exist_ok=True,parents=True)
    with log.open("xb") as stream:
        p=subprocess.Popen(call,cwd=REPO,env=env,stdout=stream,stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    print("Starting",group,stage,p.pid,flush=True)
    return p,log


def assertion(proc,joblog):
    value=proc.wait()
    if value:
        print(joblog.read_text(encoding="utf8",errors="replace")[-5000:],flush=True)
        raise RuntimeError(f"Stage failed: {joblog}")
    print("Finished",joblog.name,flush=True)


def stage(stage,*args,group="first",gpu=False):
    start=time()
    p,log=command(stage,*args,group=group,gpu=gpu)
    assertion(p,log)
    return dict(stage=stage,group=group,elapsed_s=time()-start,log=log.relative_to(RAW).as_posix())


def timeline(record, result):
    record.append(result)
    save(FIRST/"timeline.json",record)


def training_and_dev(record,group="first"):
    start=time()
    work,trainlog=command("e_train",group=group,gpu=True)
    dev,devlog=command("e_evaluate","--lanes","4",group=group)
    # A failed trainer must not keep a development watcher waiting indefinitely.
    out=FIRST.parent/group
    code=work.wait()
    if code:
        save(out/"training-incomplete.json",dict(reason=f"trainer exited {code}",log=trainlog.relative_to(RAW).as_posix()))
    assertion(dev,devlog)
    if code:
        assertion(work,trainlog)
    timeline(record,dict(stage="training+development",group=group,elapsed_s=time()-start,
                         log=trainlog.relative_to(RAW).as_posix(),development=devlog.relative_to(RAW).as_posix()))


def remaining_policy():
    hard=read(FIRST/"new-hard-index.json")
    progress=read(FIRST/"hard-progress.json")
    rate=sum(hard["admitted"].values())/max(hard["cold_wall_s"],1)
    current_dose=read(FIRST/"training-end.json")["common"]
    gpu_rates=[]
    for arm in ("B40","B256"):
        curve=read(FIRST/"curves"/f"{arm}.json")
        gpu_rates.append(current_dose/sum(x["block_s"] for x in curve))
    paired_min_s=sum(65536/r for r in gpu_rates)*1.25+600
    data_stop=cutoff("train_stop")-paired_min_s
    full_added=65345+sum(hard["admitted"].values())
    minimum=32768
    source_est=1.3*minimum/rate+600
    available=max(0.,data_stop-time())
    large=available>source_est and time()+source_est+paired_min_s+45*60<cutoff("eval_stop")
    result=dict(decision="large matched two-arm experiment" if large else "reserve old C native corpus",
                projected_large_minimum_new_G=minimum,desired_full_double_new_G=full_added,large_fit=large,
                historical_G_s=rate,source_waves=len(progress["waves"]),paired_min_train_s=paired_min_s,
                projected_min_source_s=source_est,production_window_s=available,
                large_data_stop=datetime.fromtimestamp(data_stop).astimezone().isoformat(),
                based_on="actual new Hard verified groups over source and branch wall, actual E GPU time, reserved independent confirmation")
    seal(FIRST/"remaining-allocation.json",result)
    return result


def run():
    assert MODE=="factorial"
    open_budget()
    if (FIRST/"scheduled-end.json").exists():
        return
    recorded=read(FIRST/"timeline.json") if (FIRST/"timeline.json").exists() else []
    if not (FIRST/"new-hard-index.json").exists():
        timeline(recorded,stage("e_produce"))
    if not (FIRST/"dataset.json").exists():
        timeline(recorded,stage("e_cache"))
    if not (FIRST/"development-end.json").exists():
        training_and_dev(recorded)
    if not (FIRST/"confirmation-end.json").exists() and time()+600<cutoff("eval_stop"):
        timeline(recorded,stage("e_confirm","--lanes","6"))
    if (FIRST/"confirmation-end.json").exists() and time()+600<cutoff("eval_stop"):
        if not any((FIRST/p).exists() for p in ("act1-route-results.json","act1-route-skipped.json")):
            timeline(recorded,stage("e_route","--workers","10"))
    p=FIRST/"remaining-allocation.json"
    chosen=read(p) if p.exists() else remaining_policy()
    if chosen["large_fit"]:
        if not (FIRST.parent/"large"/"new-hard-index.json").exists():
            timeline(recorded,stage("e_produce",group="large"))
        if not (FIRST.parent/"large"/"dataset.json").exists():
            timeline(recorded,stage("e_cache",group="large"))
        if not (FIRST.parent/"large"/"development-end.json").exists():
            training_and_dev(recorded,group="large")
        if not (FIRST.parent/"large"/"large-confirmation.json").exists() and time()+1200<cutoff("eval_stop"):
            timeline(recorded,stage("e_large_confirm",group="large"))
    if time()+600<cutoff("eval_stop"):
        if not (FIRST.parent/"reserve"/"new-hard-index.json").exists():
            timeline(recorded,stage("e_produce",group="reserve"))
    save(FIRST/"scheduled-end.json",dict(at=datetime.now().astimezone().isoformat(),stages=recorded,
         primary=primary_archived(),allocation=chosen["decision"]))


if __name__=="__main__":
    state=ctypes.windll.kernel32.SetThreadExecutionState
    state(CONTINUOUS|SYSTEM_REQUIRED)
    try:
        run()
    finally:
        state(CONTINUOUS)
