"""Use the existing FAST-1 Job supervisor for each independent phase."""
import os
import sys

from capacity_study import BUDGET, HERE, OUT, RAW, read
import guard

if __name__=="__main__":
    guard.HERE,guard.OUT,guard.RAW = HERE,OUT,RAW
    os.environ["FAST1_DEADLINE"] = read(BUDGET)["reap"]
    stage,*args = sys.argv[1:]
    if stage not in ("training","development","confirmation","source_worlds","condition_panel",
                      "act_pilot","recovery_check","keep_awake"):
        raise ValueError(stage)
    if stage=="keep_awake":
        resources=guard.win.resources
        def without_gpu(path, gpu=False):
            return resources(path,gpu=False)
        guard.win.resources=without_gpu
    raise SystemExit(guard.supervise(stage,args))
