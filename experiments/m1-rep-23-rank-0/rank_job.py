"""Run RANK-0 stages in isolated, deadline-supervised Windows Jobs."""
from datetime import datetime, timedelta, timezone
from argparse import ArgumentParser
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
PRIOR=HERE.with_name("m1-rep-22-act2-0")
ACT21=HERE.with_name("m1-rep-22-act2-1")
REVIEW=HERE.with_name("m1-rep-22-act2-review")
sys.path[:0]=[str(PRIOR),str(REPO/"engine/OuterPolicy")]
from act2_entry import ASSET, POLICY, ROOT as HISTORY, open_pin, pin, read, save, sha

ROOT=ASSET/"experiment-logs/rep23-rank-0"
BASE="ebe9c602a274f5d465a680ee0a69bebb7ad4f611"
ARM="Legacy-A2"
STOP="2026-12-09T23:38:00+08:00"


def output():
    return Path(os.environ["RANK0_OUTPUT"])


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("id")
    cli.add_argument("module",choices=("rank_inventory","rank_plans","rank_native","rank_tensors","rank_train","rank_eval",
                                       "rank_rollout_build","rank_rollout","rank_changed"))
    cli.add_argument("--minutes",type=float,default=25)
    cli.add_argument("--deadline",default=STOP)
    argv=sys.argv[1:]
    split=argv.index("--") if "--" in argv else len(argv)
    args=cli.parse_args(argv[:split])
    assert args.id.isascii() and args.id.replace("-", "").isalnum()
    absolute=datetime.fromisoformat(args.deadline)
    assert absolute.tzinfo is not None
    end=min(datetime.now(timezone.utc)+timedelta(minutes=args.minutes),absolute)
    assert end>datetime.now(timezone.utc)
    out=ROOT/args.id
    tmp=out/"tmp"
    tmp.mkdir(parents=True,exist_ok=False)
    os.environ.update(RANK0_OUTPUT=str(out),FAST1_DEADLINE=end.isoformat(),TMP=str(tmp),TEMP=str(tmp))
    import guard
    guard.HERE,guard.OUT,guard.RAW=HERE,out,out
    return guard.supervise(args.module,argv[split+1:])


if __name__=="__main__":
    raise SystemExit(main())
