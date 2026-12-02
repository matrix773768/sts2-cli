"""Repeat the frozen P0 D and F measurements in private asset directories."""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"WitnessProfile"))
import settings, bench, extract


def run(target):
    target.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(settings.OUT/"panel.json.gz",target/"panel.json.gz")
    settings.OUT = bench.OUT = target
    bench.STORE = bench.produce.WORK = target/"D"
    bench.common.WORK = target/"scratch"
    for mode in ("B","E","F"):
        if mode == "F":
            bench.produce.WORK = target/"F"
        bench.execute(mode,8,mode,keep=True)
    for mode in ("D","F"):
        dest = target/mode
        shutil.copyfile(target/"d-refs.json.gz",dest/"d-refs.json.gz")
        settings.OUT = extract.OUT = extract.STORE = extract.library.WORK = dest
        extract.measure(144,False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("trial")
    run(settings.assets.resolve("experiment-logs/rep9b1-p1-v1")/parser.parse_args().trial)
