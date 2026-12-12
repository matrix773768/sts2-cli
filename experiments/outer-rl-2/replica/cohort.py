"""Post-primary run. The two diagnostic readouts have their own labels."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from rl2_env import JOB
import cohort as stock


if __name__=="__main__":
    assert sys.argv[1]=="--worker" and sys.argv[2].startswith(("rep0-","rep1-"))
    import continuations as native
    from rl2_replication import initialize
    native.initialize=initialize
    stock.worker(JOB/"panels"/sys.argv[2])
