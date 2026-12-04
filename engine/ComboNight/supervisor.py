"""Independent Windows job-object controller. All research subprocesses start suspended."""
from identity import *
import subprocess,ctypes as ct,threading,traceback
from ctypes import wintypes as wt
sys.path.insert(0,str(REPO/"tools"))
from training_manager import windows as win
QUEUE=LOG/"queue-quiet";QUEUE.mkdir(exist_ok=True)
def append(name,x):
    with (LOG/name).open("a",encoding="utf8") as f:f.write(json.dumps(x)+"\n")
def spec_waiting(p):
    return any("after.py" in str(v) or "milestone.py" in str(v) for v in p.args)
def monitor(p,job,cutoff,ttl):
    memory=win.JobAccounting();begin=time.time();last_cpu=-1;last_active=begin
    while p.poll() is None:
        now=time.time()
        win.checked(win.query_job(job,1,ct.byref(memory),ct.sizeof(memory),None))
        cpu=sum(memory.times[:2])
        if cpu!=last_cpu:last_cpu=cpu;last_active=now
        if now>=cutoff or now-begin>=ttl or (now-last_active>900 and not spec_waiting(p)) or (LOG/"stop-quiet").exists() or (LOG/"resource-stop").exists():
            win.drain(job);return "cutoff" if now>=cutoff else "timeout/stalled/stop"
        time.sleep(.5)
    return "finished"
def supervise(path):
    spec=read(path);tag=path.stem;receipt=QUEUE/(tag+".done");begin=time.time();p=None;rc=None;why=""
    cutoff=END-15 if spec["role"] in ("confirm","archive","test") else GATE
    try:
        if begin>=cutoff:raise TimeoutError("stage gate closed")
        cmd=spec["argv"]
        with win.process_tree() as job,(LOG/(tag+".log")).open("ab",buffering=0) as f:
            p=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,cwd=WORK,creationflags=subprocess.CREATE_NO_WINDOW|4,env=dict(os.environ,REP12B_QUIET="1",OPENBLAS_NUM_THREADS="1",NUMEXPR_NUM_THREADS="1",RAYON_NUM_THREADS="1",PYTHONUTF8="1",PYTHONUNBUFFERED="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1"))
            try:
                win.attach(job,p.pid)
                if ct.windll.ntdll.NtResumeProcess(wt.HANDLE(int(p._handle)))!=0:raise RuntimeError("resume failed")
                write(QUEUE/(tag+".active"),dict(pid=p.pid,identity=win.process_identity(p.pid),start=begin,cutoff=cutoff,command=cmd))
                why=monitor(p,job,cutoff,spec["ttl"]);rc=p.wait(timeout=5)
            finally:
                if p.poll() is None:p.kill()
                win.drain(job)
    except BaseException:why=traceback.format_exc()
    write(receipt,dict(start=begin,end=time.time(),exit=rc,reason=why,role=spec["role"],argv=spec["argv"]))
def daemon():
    if (LOG/"complete-quiet.json").exists():raise RuntimeError("night closed")
    active={};last=0;heartbeat=0
    while time.time()<END and not (LOG/"stop-quiet").exists():
        try:
            for path in sorted(QUEUE.glob("*.json")):
                if path.stem in active or path.with_suffix(".done").exists() or (LOG/"retry-owners"/path.name).exists():continue
                t=threading.Thread(target=supervise,args=(path,));active[path.stem]=t;t.start()
            if time.time()-heartbeat>=10:
                heartbeat=time.time();sharing_retry((LOG/"dispatcher-heartbeat").touch)
            if time.time()-last>=30:
                last=time.time();r=win.resources(WORK,gpu=True)
                append("resources.jsonl",dict(epoch=last,resources=r,active=[k for k,t in active.items() if t.is_alive()]))
                write(LOG/"quiet-sensors.json",r)
                if r["disk_mb"]<3000 or (r["ram_mb"] is not None and r["ram_mb"]<400):write(LOG/"resource-stop",r)
        except (OSError,ValueError) as exc:
            print("dispatcher recovered",repr(exc),flush=True)
        time.sleep(.5)
    for t in active.values():t.join()
    write(LOG/"complete-quiet.json",dict(epoch=time.time(),deadline=END,jobs=len(list(QUEUE.glob("*.done"))),alive=0))
if __name__=="__main__":
    if sys.argv[1] in ("run","recovered"):
        from quiet_mode import envelope
        if sys.argv[1]=="recovered":write(LOG/"controller-quiet.json",win.process_identity(os.getpid()))
        with envelope(sys.argv[2] if len(sys.argv)>2 else "quiet-envelope"):daemon()
    elif sys.argv[1]=="stop":write(LOG/"stop-quiet",dict(epoch=time.time()))
    else:
        tag,role,ttl=sys.argv[2:5];argv=sys.argv[5:];p=QUEUE/(tag+".json")
        if p.exists():raise FileExistsError(p)
        write(p,dict(role=role,ttl=int(ttl),argv=argv))
