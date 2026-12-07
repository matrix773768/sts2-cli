"""Launch an isolated native or external probe in the shared Windows Job guard."""
from datetime import datetime
import os
import sys

from ceiling0_paths import HERE, OUT, RAW, cutoff
import guard

if __name__=="__main__":
    module,*args=sys.argv[1:]
    if module not in {"ceiling0_assets","ceiling0_native","ceiling0_root","ceiling0_sn","ceiling0_cs","ceiling0_cs_admit",
                       "ceiling0_sn_probe","ceiling0_fetch"}:
        raise ValueError(module)
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(cutoff("run")).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    raise SystemExit(guard.supervise(module,args))
