"""Target of the existing Windows Job supervisor, including on Windows spawn."""
import rl2_env
import sys
import cohort as stock
from rl2_env import JOB


if __name__=="__main__":
    if sys.argv[1:2]==["--worker"]:
        import continuations as native
        from rl2_rollout import initialize
        native.initialize=initialize
        stock.worker(JOB/"panels"/sys.argv[-1])
    else:
        stock.supervise("pilot-mini",4310000000,4,"sample","B0")
        stock.supervise("pilot-speed",4310000100,144,"sample","A0")
