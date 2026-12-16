"""Monitor more than 100k new files without repeatedly walking sealed shards."""
from domain5 import *
from rp_watch5 import measure

CACHE={}
def frozen():
    names=set()
    for d in ("pilot","stage2","stage5a","stage5b","population","tactical","history"):
        names.add(d)
    for d in ("target-live","target-proof","target5b-live","target5b-proof"):
        names.add(d)
    if (JOB/"stage5q/backend.json").exists():
        names.update(("target5q-live","stage5q"))
    for d in ("standard","development","held_refresh"):
        if (JOB/f"batches/{d}-complete.json.gz").exists():
            names.add("batches/"+("single" if d=="standard" else d))
    for d in ("control","initial","refresh"):
        if (JOB/f"reserve/{d}.json.gz").exists():
            names.add("reserve/"+d)
    for d in ("fixed","growth"):
        for part in ("qualify","discover","screen","confirm","refresh"):
            if (JOB/d/part/"complete.json.gz").exists():
                names.add(d+"/"+part)
    for p in (JOB/"study").glob("*/done.json"):
        names.add("study/"+p.parent.name)
    return {str(JOB/p) for p in names if (JOB/p).exists()}


def dynamic():
    immutable=frozen()
    def walk(p):
        if p in immutable:
            if p not in CACHE:
                CACHE[p]=measure(p)
            return CACHE[p]
        a=n=0
        with os.scandir(p) as entries:
            for f in entries:
                try:
                    st=f.stat(follow_symlinks=False)
                    if st.st_file_attributes&1024:
                        continue
                    if f.is_dir(follow_symlinks=False):
                        x,y=walk(f.path)
                        a+=x
                        n+=y
                    else:
                        a+=st.st_size
                        n+=1
                except FileNotFoundError:
                    pass
        return a,n
    return walk(str(JOB.parent))


def tick():
    gate(50000000,False)
    log=JOB/"meters"/f"{time.time_ns()}.jsonl"
    with log.open("xb") as f:
        when=time.time()
        last=0
        while now()<DRAIN-timedelta(seconds=45):
            t=time.time()
            a,n=dynamic()
            b,q=measure(BASE)
            docs=[p.stat().st_size for p in (REPO/"docs").glob("outer-replay-5-*.md")]
            b+=sum(docs)
            q+=len(docs)
            active=[p.name for p in (JOB/"tasks").iterdir() if not list(p.glob("jobs/*.json"))]
            m=dict(epoch=t,at=now().isoformat(),ac=power(),logical=a+b,asset=a,repository=b,
                   files=n+q,free=shutil.disk_usage(JOB).free,scan_s=time.time()-t,
                   remaining_s=int(DRAIN.timestamp()-t),new_per_s=round((a+b-last)/max(1,t-when)) if last else None,
                   active=active,closed=len(CACHE),allocation_upper=a+b+4096*(n+q))
            when,last=t,a+b
            f.write(orjson.dumps(m)+b"\n")
            f.flush()
            tmp=JOB/f"meter-{os.getpid()}.tmp"
            tmp.write_bytes(orjson.dumps(m))
            for j in range(50):
                try:
                    tmp.replace(JOB/"meter.json")
                    break
                except PermissionError:
                    time.sleep(.1)
            if not m["ac"] or m["free"]<=FLOOR+SAFE or m["allocation_upper"]>=CAP-400000000:
                if not (JOB/"stop.json").exists():
                    save(JOB/"stop.json",m)
                break
            if not (JOB/"finish-watch.json").exists():
                save(JOB/"finish-watch.json",dict(time=now().isoformat(),mode="switch to immutable shard meter"))
                print("replacement ready",m["logical"],flush=True)
            if (JOB/"stop.json").exists() or (JOB/"retire-meter.json").exists():
                break
            while time.time()-t<32 and not (JOB/"retire-meter.json").exists():
                time.sleep(2)
    print(pin(log),m,flush=True)


if __name__=="__main__":
    tick()
