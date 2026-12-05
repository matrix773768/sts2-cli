"""Wait for the settled N5 study in the Job, then start the pinned full-run protocol."""
import argparse
import subprocess
import sys
from time import sleep,time

from night_paths import HERE, OUT, cutoff


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--lanes",type=int,default=12)
    args=parser.parse_args()
    run=OUT/"run"
    while time()+600<cutoff("run_safe"):
        if (run/"N5/end.json").exists():
            if not all((run/"N6"/f).is_file() for f in ("bridge.json","training-preflight.json")):
                raise RuntimeError("N6 native bridge or PPO preflight is missing")
            raise SystemExit(subprocess.call([sys.executable,"-u",HERE/"full_train.py","--lanes",str(args.lanes)],
                                            stdout=sys.stdout,stderr=sys.stderr,
                                            creationflags=subprocess.CREATE_NO_WINDOW))
        sleep(20)
