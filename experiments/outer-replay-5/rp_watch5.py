"""Low priority capacity telemetry, distinct from each Windows Job's 3s samples."""
from domain5 import *


def measure(root):
    total=count=0
    def walk(p):
        nonlocal total,count
        with os.scandir(p) as entries:
            for e in entries:
                try:
                    st=e.stat(follow_symlinks=False)
                    if st.st_file_attributes & 1024:
                        continue
                    if e.is_dir(follow_symlinks=False):
                        walk(e.path)
                    else:
                        total+=st.st_size
                        count+=1
                except FileNotFoundError:
                    pass
    walk(root)
    return total,count


def watch():
    # The independent Job supervisor remains active during compiler saturation.
    # A normal-priority metering thread avoids Idle starvation under heavy load.
    if not (JOB/"retire.json").exists():
        save(JOB/"retire.json",dict(reason="replace initial idle-priority capacity meter",at=now().isoformat()))
    log=JOB/"meters"/f"{time.time_ns()}.jsonl"
    log.parent.mkdir(exist_ok=True)
    last=0
    when=time.time()
    with log.open("xb") as f:
        while now()<DRAIN-timedelta(seconds=45):
            t=time.time()
            a,n=measure(JOB.parent)
            b,q=measure(BASE)
            outstanding=[p.name for p in (JOB/"tasks").iterdir() if not list(p.glob("jobs/*.json"))]
            m=dict(epoch=t,at=now().isoformat(),ac=power(),logical=a+b,asset=a,repository=b,
                   files=n+q,free=shutil.disk_usage(JOB).free,scan_s=time.time()-t,
                   remaining_s=int(DRAIN.timestamp()-t),new_per_s=round((a+b-last)/max(1,t-when)) if last else None,active=outstanding)
            when,last=t,a+b
            f.write(orjson.dumps(m)+b"\n")
            f.flush()
            tmp=JOB/f"meter-{os.getpid()}.tmp"
            tmp.write_bytes(orjson.dumps(m))
            for j in range(30):
                try:
                    tmp.replace(JOB/"meter.json")
                    break
                except PermissionError:
                    time.sleep(.1)
            if not m["ac"] or m["free"]<=FLOOR+SAFE or last>=CAP-500000000:
                if not (JOB/"stop.json").exists():
                    save(JOB/"stop.json",m)
                break
            if (JOB/"stop.json").exists() or (JOB/"finish-watch.json").exists():
                break
            while time.time()-t<35 and not (JOB/"finish-watch.json").exists():
                time.sleep(2)
    print(pin(log),m,flush=True)


if __name__=="__main__":
    watch()
