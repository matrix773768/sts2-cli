"""Run each LOOP-1 stage inside a kill-on-close Windows Job."""
from datetime import datetime
import os
import sys

from loop1_paths import EXTENDED,EXTENSION_PATH,HERE,OUT,RAW,cutoff
import guard


if __name__=="__main__":
    stage,*args=sys.argv[1:]
    if stage in {"loop1_drift","loop1_analysis"} and EXTENSION_PATH.exists() and not EXTENDED:
        print("Final diagnostics will follow the authorized extended generations.",flush=True)
        raise SystemExit(0)
    stops={"loop1_source":"production","loop1_cycle":"safe","loop1_drift":"evaluation","loop1_analysis":"safe"}
    expire=cutoff(stops[stage])
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(expire).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    raise SystemExit(guard.supervise(stage,args))
