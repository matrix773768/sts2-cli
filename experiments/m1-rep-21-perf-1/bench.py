"""Run an isolated PERF-1 stage using the repository's Windows Job supervisor."""
from argparse import ArgumentParser
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "engine/OuterPolicy"))
from op_paths import ASSET, POLICY, open_pin, read, sha

ROOT = ASSET / "experiment-logs/rep21-perf-1"
BASE = "2ad6b0a3ab74e05fc2d2c26f0cc2c5e0e7cff250"
PREVIOUS = HERE.with_name("m1-rep-21-perf-0")
PANELS = PREVIOUS / "panels.json"


def verify_inputs():
    archive = read(PREVIOUS / "archive.json")
    manifest = read(PANELS)
    assert archive["panels"] == sha(PANELS) and archive["policy"] == manifest["policy"] == sha(POLICY)
    for member in (*manifest["pins"], *archive["extra_pins"].values()):
        open_pin(member)
    for path, digest in manifest["input_manifests"].items():
        assert sha(REPO / path) == digest, path
    return manifest


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("id")
    parser.add_argument("stage", choices=("native-build", "native-search", "native-run", "native-duplicates",
                                          "native-actor-battle", "native-actor-run", "negative", "trial", "relabel"))
    parser.add_argument("args", nargs="*")
    parser.add_argument("--minutes", type=float, default=25)
    parser.add_argument("--deadline", help="shared ISO 8601 deadline including time zone")
    args = parser.parse_intermixed_args()
    if not args.id.isascii() or not args.id.replace("-", "").isalnum() or args.minutes <= 0:
        parser.error("use an alphanumeric job ID and positive minutes")
    now = datetime.now(timezone.utc)
    end = now + timedelta(minutes=args.minutes)
    if args.deadline:
        deadline = datetime.fromisoformat(args.deadline.replace("Z", "+00:00"))
        if deadline.tzinfo is None or deadline <= now:
            parser.error("deadline must be in the future and carry a time zone")
        end = min(end, deadline)
    output = ROOT / args.id
    output.mkdir(parents=True, exist_ok=False)
    (output / "tmp").mkdir()
    os.environ.update(PERF21_OUTPUT=str(output), PERF21_STAGE=str(output), FAST1_DEADLINE=end.isoformat(),
                      TEMP=str(output / "tmp"), TMP=str(output / "tmp"))
    import guard
    guard.HERE, guard.OUT, guard.RAW = HERE, output, output
    return guard.supervise("run_stage", [args.stage,*args.args])


if __name__ == "__main__":
    raise SystemExit(main())
