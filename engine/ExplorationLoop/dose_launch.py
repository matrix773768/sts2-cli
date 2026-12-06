"""Run the dose trainer and native evaluation in guarded Windows Jobs."""
from datetime import datetime
import os
import sys

from dose_paths import HERE,OUT,RAW,cutoff
import guard


if __name__=="__main__":
    stage,*args=sys.argv[1:]
    limit={"dose_fit":"training","dose_eval":"evaluation","dose_analysis":"safe"}[stage]
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(cutoff(limit)).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    raise SystemExit(guard.supervise(stage,args))
