"""Isolate all workers before importing native rollout modules."""
import os,sys,subprocess,time
from datetime import datetime
from pathlib import Path
from hashlib import sha256
import orjson

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(HERE.with_name("outer-rl-2")))
import rl2_env as env
from rl2_env import infra,read,save,pin,open_pin,verify_backend,exclusive,ASSET,POLICY,BACKEND
JOB=env.JOB=infra.JOB=ASSET/"experiment-logs/outer-search-1/night01"
START=infra.START=env.START=datetime.fromisoformat("2026-12-14T23:49:30+08:00")
END=infra.END=env.END=datetime.fromisoformat("2026-12-15T07:49:30+08:00")
infra.HERE=HERE
CONTRACT=REPO/"docs/outer-search-1-contract.md"
AMENDMENT=HERE/"storage.md"
STOP_GB=100
HEAD="556b1732598a9c7822466f9cb83a0e397ffd56dc"
if not __debug__:
    raise RuntimeError("Assertions are required")


def now():
    return datetime.now(END.tzinfo)


def left():
    return (END-now()).total_seconds()


def sig(value):
    return sha256(orjson.dumps(value,option=orjson.OPT_SORT_KEYS)).hexdigest()


def fixed(path,obj):
    obj=orjson.loads(orjson.dumps(obj))
    if not path.exists():
        save(path,obj)
    assert read(path)==obj,path


def active():
    assert not (JOB/"closed.json").exists() and not (JOB/"stop.json").exists() and left()>0


def sample(m,tag):
    s=m.sample()
    gb=s["free_bytes"]/1e9
    if gb<180 and not (JOB/"warning.json").exists():
        save(JOB/"warning.json",dict(tag=tag,time=now().isoformat(),free=gb))
        print("space warning",gb,flush=True)
    if (gb<=STOP_GB or s["power"]["ac"]!=1) and not (JOB/"stop.json").exists():
        save(JOB/"stop.json",dict(tag=tag,time=now().isoformat(),power=s["power"],free=gb))
    return s


def begin():
    from monitoring import SystemMonitor
    assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=REPO,text=True).strip()==HEAD
    verify_backend()
    JOB.mkdir(exist_ok=False,parents=True)
    m=SystemMonitor()
    try:
        s=sample(m,"start")
        active()
        save(JOB/"start.json",dict(head=HEAD,time=now().isoformat(),start=START.isoformat(),end=END.isoformat(),
             policy=sha256(POLICY.read_bytes()).hexdigest(),contract=sha256(CONTRACT.read_bytes()).hexdigest(),
             engine=BACKEND,free=s["free_bytes"],power=s["power"],processors=os.cpu_count()))
        print(s['power'],s['free_bytes'],left())
    finally:
        m.close()


def job(module,args,tag,seconds=0):
    import guard
    from monitoring import SystemMonitor
    active()
    cfg=read(JOB/"start.json")
    assert cfg["head"]==HEAD and cfg["contract"]==sha256(CONTRACT.read_bytes()).hexdigest()
    assert cfg["policy"]==sha256(POLICY.read_bytes()).hexdigest()
    amendment=read(JOB/"storage.json")
    assert amendment["floor_gb"]==STOP_GB and amendment["note"]==sha256(AMENDMENT.read_bytes()).hexdigest()
    assert tag.replace("-","").isalnum() and module.startswith("os1_")
    out=JOB/"tasks"/(tag+"-"+str(time.time_ns()))
    scratch=out/"temp"
    scratch.mkdir(parents=True)
    end=min(END.timestamp()-120,time.time()+seconds) if seconds else END.timestamp()-120
    os.environ.update(FAST1_DEADLINE=datetime.fromtimestamp(end,END.tzinfo).isoformat(),
        TP8_ARM="o96",TP8_AUDIT="1",TP71_TRACE="",TP71_QUEUE="0",TP6_MODE="reference",TP2_MODE="MEK",
        PYTHONDONTWRITEBYTECODE="1",TMP=str(scratch),TEMP=str(scratch))
    guard.HERE,guard.OUT,guard.RAW=HERE,out,out
    m=SystemMonitor()
    guard.win.resources=lambda path,gpu=False:sample(m,tag)
    try:
        sample(m,tag)
        active()
        print("start",tag,now().isoformat(),round(left()),flush=True)
        code=guard.supervise(module,args)
        if code:
            raise RuntimeError((tag,code))
        print(next(out.glob("*.log")).read_text("utf8",errors="replace")[-650:],flush=True)
    finally:
        m.close()


if __name__=="__main__":
    if sys.argv[1]=="init":
        begin()
    else:
        job(sys.argv[1],sys.argv[2:],sys.argv[1].replace("_","-"))
