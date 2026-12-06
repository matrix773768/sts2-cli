"""Run native, cache and GPU jobs with absolute deadlines and process-tree receipts."""
from datetime import datetime
import os
import sys

from joint_paths import HERE, OUT, RAW, cutoff
import guard

if __name__ == "__main__":
    stage, *args=sys.argv[1:]
    if stage not in {"joint_audit","joint_cache","joint_gate","joint_fit","joint_eval","joint_battle","joint_cost"}:
        raise SystemExit(stage)
    deadline=cutoff("fit_stop" if stage=="joint_fit" else "safe")
    os.environ["FAST1_DEADLINE"]=datetime.fromtimestamp(deadline).astimezone().isoformat()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    raise SystemExit(guard.supervise(stage,args))
