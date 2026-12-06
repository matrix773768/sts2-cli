"""Guard independent research stages with a fixed Windows Job deadline."""
from datetime import datetime
import os
import sys

from pilot_portfolio_paths import HERE, OUT, RAW, cutoff
import guard

if __name__=="__main__":
    stage,*args=sys.argv[1:]
    label={"pilot_portfolio_source":"source","pilot_portfolio_run":"production",
           "pilot_portfolio_analyze":"safe"}[stage]
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(cutoff(label)).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    raise SystemExit(guard.supervise(stage,args))
