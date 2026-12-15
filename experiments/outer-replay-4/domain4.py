"""REPLAY-4 run identity. The previous native runtime and publications are read-only."""
import sys,os
from pathlib import Path
from datetime import datetime,timedelta
BASE=Path(__file__).resolve().parent
PREV,ONE,TWO,THREE=[BASE.with_name("outer-replay-"+str(k)) for k in range(4)]
sys.path[0:0]=[str(THREE),str(TWO),str(ONE),str(PREV)]
import rp_env as base
PRIOR=base.JOB
OLD=PRIOR.parents[1]/"outer-replay-1/first"
SECOND=PRIOR.parents[1]/"outer-replay-2/main"
THIRD=PRIOR.parents[1]/"outer-replay-3/main"
base.HEAD="ac00d0cb3bbfe9b22493f7ea555673fad2098944"
base.START=base.env.START=base.infra.START=datetime.fromisoformat("2026-12-15T22:01:40+08:00")
base.END=base.env.END=base.infra.END=base.START+timedelta(minutes=90)
base.JOB=base.env.JOB=base.infra.JOB=PRIOR.parents[1]/"outer-replay-4/main"
base.HERE=base.infra.HERE=BASE
base.CONTRACT=base.REPO/"docs/outer-replay-4-contract.md"
base.FLOOR=110_000_000_000
for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key]="1"
from rp_env import *
sys.path.insert(0,str(BASE))
VERSION="stage2"
for alias in ("domain3","cradle"):
    sys.modules[alias]=sys.modules[__name__]
HIST=THREE/"results"


def sealed():
    assert sha(THIRD/"closed.json")=="4487e0e6ed33ab4eaa44892a12780a269eb969c41b2eac7c6f2fe1c165db2141"
    assert sha(SECOND/"closed.json")=="e65ca398d58952ee959f5572f20abac6365616ec7c83830ca4247d7470d004b6"
    assert sha(HIST/"manifest.json")==read(THIRD/"closed.json")["manifest"]
    spec=read(SECOND/VERSION/"backend.json")
    assert spec==read(HIST/"engineering/stage2/backend.json")
    for key in ("collector","proof3"):
        open_pin(spec[key])
    return spec


def old(name):
    f=HIST/name
    assert sha(f)==read(HIST/"manifest.json")[name]
    return read(f)


if __name__=="__main__":
    spec=sealed()
    if sys.argv[1]=="init":
        assert not JOB.exists()
        main("init")
        check()
        save(JOB/VERSION/"backend.json",spec)
    else:
        assert spec==read(JOB/VERSION/"backend.json")
        assert sys.argv[1].startswith("rp_") and (HERE/(sys.argv[1]+".py")).exists()
        main(*sys.argv[1:])
