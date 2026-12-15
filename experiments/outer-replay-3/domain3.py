"""REPLAY-3 owns its workspace. Reuse the sealed SF8 native binaries read-only."""
import sys, os
from pathlib import Path
from datetime import datetime, timedelta
ROOT3=Path(__file__).resolve().parent
PREV,ONE,TWO=[ROOT3.with_name("outer-replay-"+str(i)) for i in range(3)]
sys.path[0:0]=[str(TWO),str(ONE),str(PREV)]
import rp_env as base
PRIOR=base.JOB
OLD=PRIOR.parents[1]/"outer-replay-1/first"
SECOND=PRIOR.parents[1]/"outer-replay-2/main"
base.HEAD="92d066acbd0e1def0192e6b4102f73983ee965b4"
base.START=base.env.START=base.infra.START=datetime.fromisoformat("2026-12-15T19:14:22+08:00")
base.END=base.env.END=base.infra.END=base.START+timedelta(minutes=120)
base.JOB=base.env.JOB=base.infra.JOB=PRIOR.parents[1]/"outer-replay-3/main"
base.HERE=base.infra.HERE=ROOT3
base.CONTRACT=base.REPO/"docs/outer-replay-3-contract.md"
base.FLOOR=110_000_000_000
from rp_env import *
sys.path.insert(0,str(ROOT3))
VERSION="stage2"
sys.modules["cradle"]=sys.modules[__name__]


def sealed():
    assert sha(SECOND/"closed.json")=="e65ca398d58952ee959f5572f20abac6365616ec7c83830ca4247d7470d004b6"
    assert read(SECOND/"closed.json")["manifest"]==sha(TWO/"results/manifest.json")
    spec=read(SECOND/VERSION/"backend.json")
    assert spec==read(TWO/"results/engineering/stage2/backend.json")
    for key in ("collector","proof3"):
        open_pin(spec[key])
    return spec


if __name__=="__main__":
    spec=sealed()
    if sys.argv[1]=="init":
        assert not JOB.exists()
        main("init")
        check()
        save(JOB/VERSION/"backend.json",spec)
        print("rp3",JOB,now(),flush=True)
    else:
        assert spec==read(JOB/VERSION/"backend.json")
        assert sys.argv[1].startswith("rp_") and (HERE/(sys.argv[1]+".py")).is_file()
        main(*sys.argv[1:])
