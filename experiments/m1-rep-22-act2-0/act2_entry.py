"""Isolated, deadline-supervised ACT2-0 jobs."""
from argparse import ArgumentParser
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "engine/OuterPolicy"))
from op_paths import ASSET, OUT, OV, POLICY, open_pin, pin, read, save, sha

ROOT = ASSET / "experiment-logs/rep22-act2-0"
BASE = "5104838da497d83faa893f22cfb3ce12a3135803"


def named_run(name):
    if not name.isascii() or not name.replace("-", "").isalnum():
        raise ValueError(f"Invalid run ID {name!r}")
    return ROOT / name


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("id")
    parser.add_argument("stage", choices=("build", "build-complete", "build-profile", "pilot", "confirm",
        "verification", "history", "analysis", "query", "profile", "compatibility"))
    parser.add_argument("args", nargs="*")
    parser.add_argument("--minutes", type=float, default=35)
    parser.add_argument("--deadline")
    cli = parser.parse_intermixed_args()
    end = datetime.now(timezone.utc) + timedelta(minutes=cli.minutes)
    if cli.deadline:
        absolute = datetime.fromisoformat(cli.deadline)
        if absolute.tzinfo is None:
            parser.error("Deadline requires a time zone")
        end = min(end, absolute)
    if end <= datetime.now(timezone.utc):
        parser.error("Deadline must be in the future")
    output = named_run(cli.id)
    output.mkdir(parents=True, exist_ok=False)
    temp = output / "tmp"
    temp.mkdir()
    os.environ.update(ACT2_OUTPUT=str(output), FAST1_DEADLINE=end.isoformat(), TMP=str(temp), TEMP=str(temp))
    import guard
    guard.HERE, guard.OUT, guard.RAW = HERE, output, output
    return guard.supervise("act2_stage", [cli.stage, *cli.args])


if __name__ == "__main__":
    raise SystemExit(main())
