"""Advance only after the preceding OUTER-4 receipts are sealed and verified."""
from argparse import ArgumentParser
import subprocess
import sys
from time import sleep,time

from op_paths import HERE, OUT, REPO, deadline, play_plan, read


def wait_for(name,phase):
    path=OUT/name
    while not path.exists():
        if time()>=deadline(phase):
            raise TimeoutError(f"{name} is missing at {phase}")
        sleep(10)
    return read(path)


def run(name,*args,python=sys.executable):
    subprocess.run([str(python),str(HERE/"op_paths.py"),name,*map(str,args)],cwd=REPO,check=True)


def prepare_screen():
    wait_for("engineering-acceptance.json","production")
    wait_for("play-pilot.json","production")
    run("op_eval","pilot")
    run("op_eval","lock-screen")


def forward():
    for role in ("train","dev","confirm"):
        assert wait_for(f"labels-{role}.json","production")["complete"]
    cuda=REPO.parent/"rep3e-build/venv/Scripts/python.exe"
    if not (OUT/"model-sealed.json").exists():
        run("op_train",python=cuda)
    wait_for("screen-lock.json","fit_latest")
    if not (OUT/"play-screen.json").exists():
        run("op_play","screen","--lanes",10)
    if not (OUT/"analysis-screen.json").exists():
        run("op_eval","screen")
    if not (OUT/"screen-selection.json").exists():
        run("op_eval","lock-confirm")
    selection=read(OUT/"screen-selection.json")
    if not (OUT/"play-confirm.json").exists():
        path=play_plan("confirm")
        count=len(read(path)["seeds"]) if path.exists() else selection["confirmation_count"]
        run("op_play","confirm","--count",count,"--lanes",10)
    if not (OUT/"analysis-confirm.json").exists():
        run("op_eval","confirm")
    if time()+150<deadline("recovery") and not (OUT/"boss-entries.json").exists():
        run("op_eval","boss")


if __name__=="__main__":
    cli=ArgumentParser(); cli.add_argument("task",choices=("prepare-screen","forward","historical"))
    task=cli.parse_args().task
    if task=="prepare-screen":
        prepare_screen()
    elif task=="forward":
        forward()
    else:
        wait_for("model-sealed.json","fit_latest")
        run("op_eval","historical")
