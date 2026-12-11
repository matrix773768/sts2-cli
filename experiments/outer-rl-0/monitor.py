"""Study-wide host measurements between and during supervised native jobs."""
from datetime import datetime
import os
import time
import orjson
from rl_backend import JOB, read
from monitoring import SystemMonitor


def main():
    end=datetime.fromisoformat(read(JOB/"start.json")["deadline"]).timestamp()
    dest=JOB/"host.jsonl"
    monitor=SystemMonitor()
    prev=None
    try:
        with dest.open("xb",buffering=0) as log:
            while time.time()<end and not (JOB/"monitor.done").exists():
                data=monitor.sample()
                totals=[sum(c[i] for c in data["per_cpu"]) for i in range(3)]
                size=worlds=0
                active=[]
                for folder,_,files in os.walk(JOB):
                    for name in files:
                        try:
                            size+=os.stat(os.path.join(folder,name)).st_size
                        except FileNotFoundError:
                            continue
                        worlds+=name.endswith(".receipt.json")
                    if "plan.json" in files and "result.json" not in files and "panels" in folder:
                        active.append(folder)
                t=time.time()
                row=dict(t=t,bytes=size,full=worlds,free=data["free_bytes"],mem=data["mem"],power=data["power"],
                         active=[os.path.basename(p) for p in active])
                if prev:
                    old,stamp,full=prev
                    delta=[a-b for a,b in zip(totals,old)]
                    row["system_cpu_fraction"]=1-delta[0]/max(1,delta[1]+delta[2])
                    row["full_per_s"]=(worlds-full)/(t-stamp)
                prev=totals,t,worlds
                log.write(orjson.dumps(row)+b"\n")
                if size>=9_000_000_000 or data["free_bytes"]<150_000_000_000 or (data["power"] or {}).get("ac")!=1:
                    for folder in active:
                        path=os.path.join(folder,"stop.json")
                        if not os.path.exists(path):
                            with open(path,"x") as stream:
                                stream.write(orjson.dumps(row).decode())
                for _ in range(15):
                    if (JOB/"monitor.done").exists():
                        break
                    time.sleep(1)
    finally:
        monitor.close()


if __name__=="__main__":
    main()
