"""Sequence independently supervised phases and snapshot the timed midterm."""
from argparse import ArgumentParser
from datetime import datetime
import os
from pathlib import Path
import subprocess
import sys
from time import sleep,time

from capacity_study import HERE,OUT,RAW,REPO,cutoff,read,save
from guard import win

CUDA=REPO.parent/"rep3e-build/venv/Scripts/python.exe"


def exists(filename):
    return (OUT/filename).is_file()


def job_end(token):
    path=OUT/"jobs"/f"{token}.json"
    return read(path) if path.is_file() else None


def main(initial):
    env=dict(os.environ)
    import orjson
    env["TEMP2B_COMPAT_SITE"]=str(Path(orjson.__file__).parent.parent)
    spawned={}
    results={}
    timers=[]
    resumed=False
    start=time()
    sticky_failures=[]
    output=OUT/"controller.json"
    due=datetime.fromisoformat(read(OUT/"budget-extension.json")["midterm_from_training_job_start"]).timestamp()

    def launch(label, stage, *args, device="cpu"):
        if label in spawned or label in results:
            return
        exe=str(CUDA) if device=="cuda" else sys.executable
        log=RAW/"control"/f"{label}-{int(time())}.log"
        log.parent.mkdir(parents=True,exist_ok=True)
        cmd=[exe,"-X","utf8",str(HERE/"job.py"),stage,*args]
        with log.open("xb") as stream:
            p=subprocess.Popen(cmd,env=env,cwd=REPO,stdout=stream,stderr=subprocess.STDOUT,
                               creationflags=subprocess.CREATE_NO_WINDOW)
        spawned[label]=(p,log)
        print(datetime.now().astimezone().isoformat(),"launched",label,p.pid,flush=True)

    def products():
        return dict(common=sorted(int(p.stem) for p in (OUT/"common").glob("*.json")),training_end=exists("training-end.json"),
            development_end=exists("development-end.json"),base=exists("condition-base-end.json"),
            extension=exists("condition-extension-end.json"),selection=exists("selection.json"),
            native=exists("native-confirmation.json"),conditional_16=exists("conditional-confirmation-16.json"),
            conditional_32=exists("conditional-confirmation-32.json"),recovery=exists("recovery-check.json"),
            midterm=(REPO/"docs/m1-rep-17-capacity-1-midterm.md").exists())

    last_sample=None
    while True:
        now=time()
        for label,(p,log) in tuple(spawned.items()):
            code=p.poll()
            if code is not None:
                results[label]=dict(exit=code,log=log.relative_to(RAW).as_posix(),stop=now)
                del spawned[label]
                print(datetime.now().astimezone().isoformat(),"finished",label,code,flush=True)
        snapshot=products()
        before_eval=now+180<cutoff("eval_stop")
        before_train=now+60<cutoff("train_stop")
        past_midterm=now>=due
        original=job_end(initial.training)
        devjob=job_end(initial.development)
        pilot=job_end(initial.condition)
        if original is not None and before_train and not snapshot["training_end"] and not resumed:
            if original["exit"]==0 and original["active_after"]==0:
                launch("continued-training","training",device="cuda")
                resumed=True
            elif not sticky_failures:
                sticky_failures.append("Original training exit requires review")
        if devjob is not None and devjob["exit"]!=0:
            if "Development worker needs review" not in sticky_failures:
                sticky_failures.append("Development worker needs review")
        if pilot is not None and before_eval and not snapshot["base"] and "base-labels" not in spawned and "base-labels" not in results:
            progress=OUT/"condition-base-progress.json"
            if pilot["exit"]==0 and progress.exists() and read(progress)["roots"]>=32:
                launch("base-labels","condition_panel","base","--lanes",str(initial.label_lanes))
            elif "Mixed-load pilot did not finish its first two waves" not in sticky_failures:
                sticky_failures.append("Mixed-load pilot did not finish its first two waves")
        if before_eval and snapshot["base"] and not snapshot["extension"] and not exists("condition-extension-skipped.json"):
            launch("extension-labels","condition_panel","extension","--lanes",str(initial.label_lanes))
        if past_midterm and not snapshot["midterm"]:
            from midterm import main as make_report
            make_report()
        final_training=snapshot["training_end"] or (not before_train and original is not None and "continued-training" not in spawned)
        if final_training and not snapshot["recovery"] and before_eval:
            launch("recovery","recovery_check",device="cuda")
        if snapshot["development_end"] and past_midterm and before_eval:
            launch("independent-native","confirmation","native","--lanes","4")
            labels_closed=snapshot["extension"] or exists("condition-extension-skipped.json") or (
                "extension-labels" in results and not snapshot["extension"]) or (
                "base-labels" in results and not snapshot["base"])
            base_available=snapshot["base"] or ("base-labels" in results and exists("condition-base-progress.json"))
            if base_available and labels_closed and not (snapshot["conditional_16"] or snapshot["conditional_32"]):
                launch("independent-value","confirmation","condition")
        if before_eval and snapshot["native"] and (snapshot["conditional_16"] or snapshot["conditional_32"]):
            if "independent-native" in results and results["independent-native"]["exit"]==0:
                launch("full-act-gate","act_pilot")
        if last_sample is None or now-last_sample>=60:
            timers.append(dict(epoch=now,system_cpu=win.cpu_times(),**win.resources(REPO,gpu=True)))
            save(OUT/"control-resources.json",timers)
            last_sample=now
        save(output,dict(start=start,sample=now,initial=dict(training=initial.training,development=initial.development,
                 condition=initial.condition),running={k:v[0].pid for k,v in spawned.items()},results=results,
                 progress=snapshot,requires_review=sticky_failures))
        blocked=[k for k,v in results.items() if v["exit"]!=0]
        complete=(final_training and snapshot["development_end"] and snapshot["recovery"] and
                  snapshot["native"] and (snapshot["conditional_16"] or snapshot["conditional_32"]) and "full-act-gate" in results)
        if complete and not spawned and past_midterm:
            break
        if now>=cutoff("reap") and not spawned:
            break
        if blocked:
            print("Review required:",blocked,flush=True) if not exists("controller-failure.json") else None
            save(OUT/"controller-failure.json",dict(phase=blocked,results=results))
        sleep(15)
    save(OUT/"controller-end.json",dict(at=datetime.now().astimezone().isoformat(),progress=products(),
                                      results=results,requires_review=sticky_failures))
    print("Controller ended",flush=True)


if __name__=="__main__":
    cmd=ArgumentParser()
    cmd.add_argument("--training",required=True)
    cmd.add_argument("--development",required=True)
    cmd.add_argument("--condition",required=True)
    cmd.add_argument("--label-lanes",type=int,default=4)
    main(cmd.parse_args())
