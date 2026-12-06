"""Run research stages in independently drained Windows Jobs."""
from datetime import datetime
import os
import sys

from scale_portfolio_paths import HERE, OUT, RAW, cutoff
import guard

if __name__=="__main__":
    stage,*args=sys.argv[1:]
    label={"scale_portfolio_source":"source","scale_portfolio_run":"production",
           "scale_portfolio_analyze":"analysis","scale_portfolio_tail":"tail"}[stage]
    if stage=="scale_portfolio_tail" and args:
        label=args[0]
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(cutoff(label)).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    raise SystemExit(guard.supervise(stage,args))
