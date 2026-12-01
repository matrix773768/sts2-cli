"""One hard wall allocation per arm, in predeclared order, from the step-zero migrations."""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[2]/"rep6b-work"
OUT=HERE.parents[1]/"experiments/m1-rep-6b"

def main():
    spec=json.loads((OUT/"contract.json").read_bytes())
    for arm in spec["order"]:
        folder=WORK/"formal"/arm
        folder.mkdir(parents=True,exist_ok=True)
        if not (folder/"latest.pt").exists():
            shutil.copyfile(WORK/"engineering"/arm/"start.pt",folder/"latest.pt")
        inv=[json.loads(p.read_bytes()) for p in folder.glob("invocation-*.json")]
        if any(r["reason"]=="wall budget" for r in inv):continue
        remaining=spec["budget_per_arm_s"]-sum(r["elapsed_s"] for r in inv)
        if remaining<=0:raise RuntimeError((arm,"budget"))
        print("START",arm,remaining,flush=True)
        subprocess.run([sys.executable,"-B",HERE/"runner.py",arm,"--out",folder,"--wall-seconds",str(remaining)],check=True)
        print("END",arm,flush=True)
if __name__=="__main__":main()
