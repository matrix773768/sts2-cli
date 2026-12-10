"""Isolated, deadline-supervised baseline audit jobs."""
from argparse import ArgumentParser
from datetime import datetime
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path[:0]=[str(REPO/"experiments/m1-rep-22-act2-0"),str(REPO/"experiments/m1-rep-23-rank-1")]
from act2_entry import ASSET, OUT as OUTER4, POLICY, open_pin, pin, read, save, sha

ROOT=ASSET/"experiment-logs/baseline-audit-0"
ACT2=ASSET/"experiment-logs/rep22-act2-0"
RANK1=ASSET/"experiment-logs/rep23-rank-1"
PANELS={"outer4":(4022500000,1024),"act2":(4022710000,1024)}
BASE="ea272ba748ab834b65da46f4283eab13cd1846bd"


def output():
    return Path(os.environ["BASELINE_AUDIT_OUTPUT"])


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("id")
    cli.add_argument("module",choices=("audit_build","audit_play","audit_analysis","audit_identity","audit_stats",
                                      "audit_old","audit_reconcile"))
    cli.add_argument("--deadline",required=True)
    split=sys.argv.index("--") if "--" in sys.argv else len(sys.argv)
    args=cli.parse_args(sys.argv[1:split])
    deadline=datetime.fromisoformat(args.deadline)
    assert deadline.tzinfo and deadline>datetime.now(deadline.tzinfo)
    assert args.id.isascii() and args.id.replace("-","").isalnum()
    folder=ROOT/args.id
    tmp=folder/"tmp"
    tmp.mkdir(parents=True,exist_ok=False)
    os.environ.update(BASELINE_AUDIT_OUTPUT=str(folder),FAST1_DEADLINE=deadline.isoformat(),TMP=str(tmp),TEMP=str(tmp))
    import guard
    guard.HERE,guard.OUT,guard.RAW=HERE,folder,folder
    return guard.supervise(args.module,sys.argv[split+1:])


if __name__=="__main__":
    raise SystemExit(main())
