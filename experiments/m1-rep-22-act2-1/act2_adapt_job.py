"""ACT2-1 jobs with isolated outputs and a kill-on-close Windows Job."""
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

ROOT = ASSET / "experiment-logs/rep22-act2-1"
BASE = "c8b5a03f78a6d4c05c4670032029bbcec0672a7b"
TIERS = ("Elite", "Boss")
DOMAINS = {"engineering": (4022800000, 16), "same-root": (4022810000, 192),
           "natural": (4022820000, 512), "two-act": (4022830000, 512)}


def output():
    return Path(os.environ["ACT21_OUTPUT"])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("id")
    parser.add_argument("module", choices=("act2_c_inventory", "adapt", "act2_adapt_build", "native_eval",
                                           "hive_build", "hive", "root_eval", "analysis", "audit_c"))
    parser.add_argument("--minutes", type=float, default=30)
    parser.add_argument("--deadline")
    argv = sys.argv[1:]
    split = argv.index("--") if "--" in argv else len(argv)
    cli = parser.parse_args(argv[:split])
    end = datetime.now(timezone.utc) + timedelta(minutes=cli.minutes)
    if cli.deadline:
        absolute = datetime.fromisoformat(cli.deadline)
        if absolute.tzinfo is None:
            parser.error("Deadline requires a time zone")
        end = min(end, absolute)
    if not cli.id.isascii() or not cli.id.replace("-", "").isalnum():
        parser.error("Invalid run ID")
    if end <= datetime.now(timezone.utc):
        parser.error("Deadline has passed")
    out = ROOT / cli.id
    temp = out / "tmp"
    temp.mkdir(parents=True, exist_ok=False)
    os.environ.update(ACT21_OUTPUT=str(out), FAST1_DEADLINE=end.isoformat(), TMP=str(temp), TEMP=str(temp))
    import guard
    guard.HERE, guard.OUT, guard.RAW = HERE, out, out
    return guard.supervise(cli.module, argv[split + 1:])


if __name__ == "__main__":
    raise SystemExit(main())
