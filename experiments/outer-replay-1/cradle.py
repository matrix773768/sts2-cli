"""Per-process rebinding of the previous supervisor. No writes into previous roots."""
from pathlib import Path
import os
import sys
from datetime import datetime,timedelta
HERE=Path(__file__).resolve().parent
PREV=HERE.with_name("outer-replay-0")
sys.path.insert(0,str(PREV))
import rp_env as base
PRIOR=base.JOB
base.HEAD="385ea67d9e8f21d882e16260c9aa8ae2918358c9"
base.START=base.env.START=base.infra.START=datetime.fromisoformat("2026-12-15T15:04:40+08:00")
base.END=base.env.END=base.infra.END=base.START+timedelta(minutes=120)
base.JOB=base.env.JOB=base.infra.JOB=base.ASSET/"experiment-logs/outer-replay-1/first"
base.HERE=base.infra.HERE=HERE
base.FLOOR=150_000_000_000
base.CONTRACT=base.REPO/"docs/outer-replay-1-contract.md"
from rp_env import *
sys.path.insert(0,str(HERE))
VERSION="stage1"
if __name__=="__main__":
    if sys.argv[1]=="init":
        assert (PRIOR/"closed.json").exists() and not JOB.exists()
        assert sha(PRIOR/"closed.json")=="4fc0ff6294202a799da6d13c7026638375e03ebd631d7a416aa0fe1c8d0baeed"
    else:
        assert sys.argv[1].startswith("rp_") and (HERE/(sys.argv[1]+".py")).is_file()
        assert sha(POLICY)==read(JOB/"start.json")["policy"]
    main(*sys.argv[1:])
