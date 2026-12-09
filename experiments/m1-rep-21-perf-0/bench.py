"""Run frozen REP-21 performance panels under a deadline-bounded Windows Job."""
import argparse
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "engine/OuterPolicy"))
from op_paths import ASSET

ROOT = ASSET / "experiment-logs/rep21-perf-0"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", help="new receipt directory name")
    parser.add_argument("panel", choices=("freeze", "battle", "run", "build", "stress", "relabel", "menus", "learn", "audit"))
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--minutes", type=float, default=15)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--profile", action="store_true")
    parser.add_argument("--official-only", action="store_true")
    parser.add_argument("--absolute-deadline", help="shared ISO 8601 deadline")
    args = parser.parse_args()
    if not args.id.isascii() or not args.id.replace("-", "").isalnum():
        parser.error("use an ASCII alphanumeric receipt ID with optional hyphens")
    if args.minutes <= 0 or args.workers <= 0 or (args.limit is not None and args.limit <= 0):
        parser.error("minutes, workers and limit must be positive")
    now = datetime.now(timezone.utc)
    end = now + timedelta(minutes=args.minutes)
    if args.absolute_deadline:
        stamp = args.absolute_deadline
        shared = datetime.fromisoformat(stamp[:-1] + "+00:00" if stamp.endswith("Z") else stamp)
        if shared.tzinfo is None or shared <= now:
            parser.error("shared deadline must be in the future and include its time zone")
        end = min(end, shared)
    path = ROOT / args.id
    path.mkdir(parents=True, exist_ok=False)
    (path / "tmp").mkdir()
    os.environ.update(PERF21_OUTPUT=str(path), FAST1_DEADLINE=end.isoformat(),
                      TEMP=str(path / "tmp"), TMP=str(path / "tmp"))
    import guard
    guard.HERE, guard.OUT, guard.RAW = HERE, path, path
    command = [args.panel, str(args.workers), str(args.limit or 0), args.device,
               str(int(args.profile)), str(int(args.official_only))]
    return guard.supervise("worker", command)


if __name__ == "__main__":
    raise SystemExit(main())
