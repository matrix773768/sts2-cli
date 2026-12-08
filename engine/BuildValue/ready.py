"""Start the already frozen train/evaluate jobs once their prerequisite receipts exist."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys
from time import sleep,time

from bv_paths import HERE, OUT, REPO, deadline, read, save

CUDA=REPO.parent/"rep3e-build/venv/Scripts/python.exe"


def labels_complete(role):
    path=OUT/f"labels-{role}-main.json.gz"
    if not path.exists():
        return False
    data=read(path)["summary"]
    return data["received"]==data["assigned"]


def wait_for(check,until):
    while not check():
        if time()>=until:
            raise TimeoutError("required receipts did not complete before the registered stop line")
        sleep(20)


def run():
    wait_for(lambda: all((OUT/f).exists() for f in (
        "engineering-cpu.json","engineering-cuda.json","plan-train.json.gz","plan-dev.json.gz",
        "plan-confirm.json.gz","plan-marginal.json.gz")) and labels_complete("train") and labels_complete("dev"),
        deadline("training")-12*60)
    assert CUDA.is_file()
    subprocess.run([CUDA,HERE/"bv_paths.py","train"],cwd=REPO,check=True)
    assert (OUT/"model-sealed.json").exists()
    wait_for(lambda:labels_complete("confirm") and labels_complete("marginal"),deadline("hard")-5*60)
    subprocess.run([sys.executable,HERE/"bv_paths.py","evaluate"],cwd=REPO,check=True)


if __name__=="__main__":
    run()
