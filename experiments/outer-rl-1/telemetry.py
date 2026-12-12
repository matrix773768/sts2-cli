"""Lightweight host samples between and during native jobs, with stop signals."""
from orl_job import JOB, END, exclusive, read, save
from monitoring import SystemMonitor
import os
import time
import orjson


def main():
    monitor = SystemMonitor()
    previous = None
    cache = {}
    try:
        with (JOB/"host.jsonl").open("ab",buffering=0) as log:
            while time.time()<END.timestamp() and not (JOB/"monitor.done").exists():
                system = monitor.sample()
                totals = [sum(cpu[i] for cpu in system["per_cpu"]) for i in range(3)]
                active = []
                size = 0
                for base,_,files in os.walk(JOB):
                    if "plan.json" in files and "result.json" not in files:
                        active.append(base)
                    for name in files:
                        path = os.path.join(base,name)
                        try:
                            size += os.stat(path).st_size
                            if name.endswith(".receipt.json") and path not in cache:
                                item = orjson.loads(open(path,"rb").read())
                                cache[path] = item["full"],item["effective"]
                        except FileNotFoundError:
                            continue
                now = time.time()
                full = sum(v[0] for v in cache.values())
                row = dict(time=now,bytes=size,full=full,effective=sum(v[1] for v in cache.values()),
                    active=[os.path.basename(p) for p in active],free=system["free_bytes"],
                    mem=system["mem"],power=system["power"])
                if previous:
                    old,t,n = previous
                    dt = [a-b for a,b in zip(totals,old)]
                    row.update(cpu=1-dt[0]/max(1,dt[1]+dt[2]),full_per_s=(full-n)/(now-t))
                previous = totals,now,full
                log.write(orjson.dumps(row)+b"\n")
                if size>=9_000_000_000 or row["free"]<150_000_000_000 or (row["power"] or {}).get("ac")!=1:
                    save(JOB/"halt.json",row)
                    for base in active:
                        dest = JOB/"panels"/os.path.basename(base)/"stop.json"
                        if not dest.exists():
                            save(dest,row)
                for _ in range(30):
                    if (JOB/"monitor.done").exists():
                        return
                    time.sleep(1)
    finally:
        monitor.close()


if __name__=="__main__":
    with exclusive("telemetry"):
        main()
