"""Pinned OUTER-1 identities and supervised Windows job entry."""
from datetime import datetime
from pathlib import Path
import os
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name("OuterBuild")))
from paths20 import ASSET, OUT as PRIOR, POLICY, REPO, open_pin, pin, read, save, sha

OUT=REPO/"experiments/m1-rep-20-outer-1"
RAW=ASSET/"experiment-logs/rep20-outer-1/first"
CHECKPOINT=ASSET/"checkpoints/rep20-outer-1/first"
CLOCK=read(OUT/"clock.json")
BASE="b357777c5a177760ad4b67e23e9d4f36c3fdff01"
DOMAINS={"train":(4022200000,8192),"dev":(4022220000,1024),
         "confirm":(4022230000,1024),"marginal":(4022240000,1024)}
DOSES={"train":2,"dev":8,"confirm":16,"marginal":16}
ARM="B2-NBC"


def deadline(phase):
    return datetime.fromisoformat(CLOCK[phase]).timestamp()


def isolation():
    prior=read(PRIOR/"source-isolation.json")
    exclude={**prior["previous"],**prior["domains"]}
    for name,(start,size) in DOMAINS.items():
        for other,(lo,width) in {**exclude,**DOMAINS}.items():
            if other!=name:
                assert start+size<=lo or lo+width<=start,(name,other)
    return dict(reserved=DOMAINS,excluded=exclude,prior_sha256=sha(PRIOR/"source-isolation.json"))


def native_lab():
    import official20
    from runtime20 import Lab
    official20.RAW=RAW
    return Lab()


if __name__=="__main__":
    import guard
    task,*args=sys.argv[1:]
    assert task in {"produce","train","evaluate","check","design","enemy_export"}
    guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
    os.environ["FAST1_DEADLINE"]=CLOCK["hard"]
    raise SystemExit(guard.supervise(task,args))
