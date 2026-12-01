"""Sample board telemetry until the bounded training invocation exits."""
import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import time

def sample(run,budget):
    path=run/"gpu.csv"
    fields=("utilization.gpu","memory.used","power.draw","temperature.gpu")
    start=time.monotonic()
    with path.open("x",newline="",encoding="utf8") as f:
        w=csv.writer(f)
        w.writerow(("utc","elapsed_seconds","gpu_percent","board_mib","board_watts","gpu_celsius"))
        while not list(run.glob("invocation-*.json")) and time.monotonic()-start<budget:
            cmd=["nvidia-smi","--query-gpu="+",".join(fields),"--format=csv,noheader,nounits"]
            rows=subprocess.check_output(cmd,text=True,timeout=10).splitlines()
            for r in rows:w.writerow([datetime.now(timezone.utc).isoformat(),round(time.monotonic()-start,2),*map(str.strip,r.split(","))])
            f.flush()
            time.sleep(30)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("budget",type=float)
    a=p.parse_args()
    sample(a.run,a.budget)
