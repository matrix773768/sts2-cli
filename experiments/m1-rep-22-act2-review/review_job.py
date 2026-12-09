"""Supervised read-only extraction and original-policy detail recovery."""
from argparse import ArgumentParser
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PRIOR = HERE.with_name("m1-rep-22-act2-0")
sys.path[:0] = [str(PRIOR), str(REPO / "engine/OuterPolicy")]
from act2_entry import ASSET, POLICY, ROOT as HISTORY, open_pin, pin, read, save, sha

ROOT = ASSET / "experiment-logs/rep22-act2-review"
BASE = "092abae7aa6e18956a96f54e51aa398519d66991"
ARM = "Legacy-A2"


def output():
    return Path(os.environ["ACT2_REVIEW_OUTPUT"])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("id")
    parser.add_argument("module", choices=("review_index", "review_build", "review_capture", "review_paths"))
    parser.add_argument("--minutes", type=float, default=20)
    parser.add_argument("--deadline")
    argv = sys.argv[1:]
    split = argv.index("--") if "--" in argv else len(argv)
    cli = parser.parse_args(argv[:split])
    assert cli.id.isascii() and cli.id.replace("-", "").isalnum()
    end = datetime.now(timezone.utc) + timedelta(minutes=cli.minutes)
    if cli.deadline:
        absolute = datetime.fromisoformat(cli.deadline)
        assert absolute.tzinfo is not None
        end = min(end, absolute)
    out = ROOT / cli.id
    temp = out / "tmp"
    temp.mkdir(parents=True, exist_ok=False)
    os.environ.update(ACT2_REVIEW_OUTPUT=str(out), FAST1_DEADLINE=end.isoformat(), TMP=str(temp), TEMP=str(temp))
    import guard
    guard.HERE, guard.OUT, guard.RAW = HERE, out, out
    return guard.supervise(cli.module, argv[split+1:])


if __name__ == "__main__":
    raise SystemExit(main())
