"""Separate subprocess entry so the frozen PPO callback remains untouched."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from rl2_env import JOB
import cohort as stock


if __name__=="__main__":
    assert sys.argv[1]=="--worker" and sys.argv[2].startswith(("smoke-","live-"))
    import continuations as native
    from profile_live import initialize
    native.initialize=initialize
    stock.worker(JOB/"panels"/sys.argv[2])
