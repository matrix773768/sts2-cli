from datetime import datetime
import os
import sys

from verify_portfolio_paths import HERE, OUT, RAW, cutoff
import guard

if __name__=="__main__":
    name,*args=sys.argv[1:]
    stage={"verify_portfolio_source":"source","verify_portfolio_battle":"run"}[name]
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(cutoff(stage)).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    raise SystemExit(guard.supervise(name,args))
