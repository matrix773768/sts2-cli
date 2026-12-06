"""Run isolated read-only analysis and bounded native probes under Windows Job."""
from datetime import datetime
import os
import sys

from portfolio_paths import HERE, OUT, RAW, cutoff
import guard

if __name__=="__main__":
    stage,*args=sys.argv[1:]
    limit="probe" if stage=="portfolio_probe" else "safe"
    if stage not in {"portfolio_probe","portfolio_data","portfolio_stats","portfolio_terminal"}:
        raise ValueError(stage)
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(cutoff(limit)).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    raise SystemExit(guard.supervise(stage,args))
