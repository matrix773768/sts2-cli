"""Run native and training work inside the frozen Windows Job guard."""
from datetime import datetime
import os
import sys

from shared_paths import HERE, OUT, RAW, cutoff
import guard

if __name__=="__main__":
    stage,*args=sys.argv[1:]
    if stage not in {"shared_build","shared_source","shared_produce","shared_gate","shared_fit","shared_battle","shared_retro"}:
        raise SystemExit(stage)
    when="production_stop" if stage=="shared_produce" and args[0]=="main" else "safe"
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(cutoff(when)).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    raise SystemExit(guard.supervise(stage,args))
