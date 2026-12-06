"""Use the accepted Windows Job supervisor and absolute stage cutoffs."""
from datetime import datetime
import os
import sys
from general_paths import HERE,OUT,RAW,cutoff
import guard

if __name__=="__main__":
    stage,*args=sys.argv[1:]
    if stage not in {"general_sources","general_data","general_gate","general_fit","general_battle","general_diagnostics"}:
        raise SystemExit(stage)
    deadline=cutoff("production_stop" if stage=="general_data" and args[0]=="main" else "safe")
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(deadline).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    raise SystemExit(guard.supervise(stage,args))
