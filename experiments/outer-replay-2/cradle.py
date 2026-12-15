"""The RP2 batch owns its own clock, Windows jobs, evidence and immutable outputs."""
from pathlib import Path
import sys
from datetime import datetime,timedelta
HERE=Path(__file__).resolve().parent
PREV=HERE.with_name("outer-replay-0")
ONE=HERE.with_name("outer-replay-1")
sys.path[0:0]=[str(PREV),str(ONE)]
import rp_env as base
PRIOR=base.JOB
OLD=PRIOR.parents[1]/"outer-replay-1/first"
base.HEAD="0e08b2b75e3da244fdb6ef9b039480c796e2672c"
base.START=base.env.START=base.infra.START=datetime.fromisoformat("2026-12-15T17:08:05+08:00")
base.END=base.env.END=base.infra.END=base.START+timedelta(minutes=120)
base.JOB=base.env.JOB=base.infra.JOB=base.ASSET/"experiment-logs/outer-replay-2/main"
base.HERE=base.infra.HERE=HERE
base.CONTRACT=base.REPO/"docs/outer-replay-2-contract.md"
# Stop with headroom for final records. Count the batch independently of other disk activity.
base.FLOOR=135_000_000_000
from rp_env import *
sys.path.insert(0,str(HERE))
VERSION="stage2"
sample_old=base.sample
last_check=0


def monitored(m,name):
    global last_check
    s=sample_old(m,name)
    if time.monotonic()-last_check>90 and not (JOB/"stop.json").exists():
        total=0
        for root,folders,files in os.walk(JOB):
            for f in files:
                try:
                    total+=os.stat(os.path.join(root,f)).st_size
                except FileNotFoundError:
                    pass
        if total>=28_000_000_000:
            save(JOB/"stop.json",dict(stage=name,bytes=total,time=now().isoformat()))
        last_check=time.monotonic()
    return s


base.sample=monitored
if __name__=="__main__":
    sys.modules["cradle"]=sys.modules[__name__]
    assert sha(OLD/"closed.json")=="41f341bd5b6591d7d53bdf410f4c7c651150d86bb8ae0258e0624036e2723509"
    if sys.argv[1]=="init":
        assert not JOB.exists()
    else:
        assert sys.argv[1].startswith("rp_") and (HERE/(sys.argv[1]+".py")).is_file()
    main(*sys.argv[1:])
