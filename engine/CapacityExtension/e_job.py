"""The existing, hard-bounded Windows Job supervisor for CAPACITY-1E."""
import os
import sys

from e_paths import BUDGET,HERE,OUT,RAW,open_budget,read
import guard

if __name__=="__main__":
    open_budget()
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    os.environ["FAST1_DEADLINE"]=read(BUDGET)["reap"]
    stage,*args=sys.argv[1:]
    if stage not in ("e_produce","e_cache","e_train","e_evaluate","e_confirm","e_awake","e_route","e_large_confirm"):
        raise ValueError(stage)
    if stage=="e_awake":
        resources=guard.win.resources
        def without_gpu(path,gpu=False):
            return resources(path,gpu=False)
        guard.win.resources=without_gpu
    raise SystemExit(guard.supervise(stage,args))
