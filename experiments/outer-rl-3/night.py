"""Night experiment. Isolate the output root before importing a worker."""
from datetime import datetime
from pathlib import Path
from hashlib import sha256
import sys,shutil

HOME=Path(__file__).resolve().parent
TWO=HOME.with_name("outer-rl-2")
sys.path.insert(0,str(TWO))
import rl2_env as base
from rl2_env import ONE,OLD,infra,BACKEND,ASSET,POLICY,read,save,pin,open_pin,verify_backend,exclusive
HISTORY=base.JOB
JOB=base.JOB=infra.JOB=ASSET/"experiment-logs/outer-rl-3/20261214-0151"
START=base.START=infra.START=datetime.fromisoformat("2026-12-14T01:51:10+08:00")
END=base.END=infra.END=datetime.fromisoformat("2026-12-14T09:50:00+08:00")
infra.HERE=HOME
BASE="e81bded3be86788e836651761de3c57361ff708b"
active=base.active

def now():
    return datetime.now(END.tzinfo)

def left():
    return (END-now()).total_seconds()

def launch():
    from monitoring import SystemMonitor
    active()
    verify_backend()
    monitor=SystemMonitor()
    try:
        sample=monitor.sample()
        assert sample["power"]["ac"]==1
    finally:
        monitor.close()
    JOB.mkdir(parents=True,exist_ok=False)
    start=dict(base=BASE,start=START.isoformat(),deadline=END.isoformat(),when=now().isoformat(),
        official=sha256(POLICY.read_bytes()).hexdigest(),backend=BACKEND,free=shutil.disk_usage(ASSET).free)
    save(JOB/"start.json",start)
    print(start["free"],left(),sample["power"])
    save(JOB/"models/M0.json",read(HISTORY/"models/B0.json"))

if __name__=="__main__":
    if "watch" in sys.argv:
        from telemetry import main
        with exclusive("telemetry"):
            main()
    else:
        launch()
