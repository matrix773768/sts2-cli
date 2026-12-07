from datetime import datetime
import os
import sys

from act_portfolio_paths import HERE, OUT, RAW, cutoff
import guard

if __name__=="__main__":
    module,*args=sys.argv[1:]
    key={"act_portfolio_build":"pilot","act_portfolio_run":"pilot" if args==["--pilot"] else "run"}[module]
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(cutoff(key)).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    raise SystemExit(guard.supervise(module,args))
