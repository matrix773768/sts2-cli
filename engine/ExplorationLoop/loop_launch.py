"""Research stages supervised by the accepted kill-on-close Windows Job."""
from datetime import datetime
import os
import sys

from loop_paths import HERE,OUT,RAW,cutoff
import guard

if __name__=="__main__":
    stage,*args=sys.argv[1:]
    if stage not in {"loop_scout","loop_labels","loop_cost","loop_analyze"}:raise SystemExit(stage)
    expire=cutoff("production" if stage in {"loop_scout","loop_labels","loop_cost"} else "safe")
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(expire).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    raise SystemExit(guard.supervise(stage,args))
