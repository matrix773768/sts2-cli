"""Isolated RANK-0.1 Windows Jobs."""
from argparse import ArgumentParser
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("m1-rep-23-rank-0")
sys.path.insert(0, str(PARENT))
from rank_job import ASSET, POLICY, ROOT as RANK0, open_pin, output, pin, read, save, sha

ROOT = ASSET/"experiment-logs/rep23-rank-0.1"
BASE = "bc2a149392aebfa0a6650d0c1c5ba90c0ab33a4f"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("id")
    parser.add_argument("module", choices=("witness", "reliability", "regional", "tactics", "rank01_build"))
    parser.add_argument("--minutes", type=float, default=25)
    parser.add_argument("--deadline")
    argv = sys.argv[1:]
    sep = argv.index("--") if "--" in argv else len(argv)
    args = parser.parse_args(argv[:sep])
    assert args.id.isascii() and args.id.replace("-", "").isalnum()
    now = datetime.now(timezone.utc)
    end = now+timedelta(minutes=args.minutes)
    if args.deadline:
        deadline = datetime.fromisoformat(args.deadline)
        assert deadline.tzinfo is not None
        end = min(end, deadline)
    assert end > now
    path = ROOT/args.id
    tmp = path/"tmp"
    tmp.mkdir(parents=True, exist_ok=False)
    os.environ.update(RANK0_OUTPUT=str(path), FAST1_DEADLINE=end.isoformat(), TMP=str(tmp), TEMP=str(tmp))
    import guard
    guard.HERE, guard.OUT, guard.RAW = HERE, path, path
    return guard.supervise(args.module, argv[sep+1:])


if __name__ == "__main__":
    raise SystemExit(main())
