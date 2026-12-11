"""Configure and run THROUGHPUT-6 with the frozen P pool, supervisor and FULL verifier."""
from argparse import ArgumentParser
from datetime import datetime, timedelta
from pathlib import Path
import os
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("throughput-4")))
from state import ASSET, FLOOR, POLICY, WARNING, now, open_pin, pin, read, save, sha
from affinity_run import run_campaign
from monitoring import SystemMonitor

ROOT = ASSET / "experiment-logs/throughput-6"
BASE = "2d14db80090234375d079fd81dd8464a289c3939"
START = datetime.fromisoformat("2026-12-11T11:51:25+08:00")
REPLAY = os.environ.get("TP6_REPLAY")
if REPLAY:
    assert REPLAY.isascii() and REPLAY.replace("-", "").isalnum()
    ROOT = ROOT.with_name("throughput-6-replay-" + REPLAY)
    START = datetime.fromisoformat(os.environ["TP6_REPLAY_START"])
    assert START.tzinfo is not None
END = START + timedelta(minutes=120)
DISPATCH_END = END - timedelta(minutes=12)
CAP = 3_000_000_000


def initialize():
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if REPLAY:
        subprocess.run(["git", "merge-base", "--is-ancestor", BASE, head], check=True)
    else:
        assert head == BASE
    upstream = read(ROOT.with_name("throughput-5") / "study.json")
    assert upstream["policy"] == sha(POLICY)
    refs = upstream["upstream"]
    for ref in refs.values():
        open_pin(ref)
    for key in ("ek", "d", "pool"):
        open_pin(read(open_pin(refs[key]))["binary"])
    free = shutil.disk_usage(ASSET).free
    assert free >= FLOOR + CAP
    monitor = SystemMonitor()
    try:
        environment, sample = monitor.inventory(), monitor.sample()
    finally:
        monitor.close()
    ROOT.mkdir(exist_ok=False)
    save(ROOT / "study.json", dict(base=BASE, repository_head=head, started=START.isoformat(), end=END.isoformat(),
         dispatch_end=DISPATCH_END.isoformat(), free=free, floor=FLOOR, warning=WARNING, cap=CAP,
         policy=upstream["policy"], upstream=refs, environment=environment, sample=sample))


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("job")
    cli.add_argument("mode", nargs="?", choices=("p", "reference", "audit", "shadow", "actor", "condition"))
    cli.add_argument("panel", nargs="?", choices=("fixed", "holdout", "extension"))
    cli.add_argument("--menus", type=int)
    cli.add_argument("--skip", type=int, default=0)
    cli.add_argument("--limit", type=int)
    cli.add_argument("--profile", action="store_true")
    cli.add_argument("--score-rows", choices=("indexed", "shadow"))
    cli.add_argument("--trace", action="store_true")
    cli.add_argument("--deadline", type=datetime.fromisoformat, default=DISPATCH_END)
    args = cli.parse_args()
    if args.job == "initialize":
        initialize()
        return
    assert args.mode and args.panel and now() < args.deadline <= DISPATCH_END
    assert not args.skip or args.panel == "extension"
    assert not args.limit or args.panel in ("fixed", "holdout") and 6 <= args.limit <= 144 and args.limit % 6 == 0
    if args.panel != "fixed":
        selection = read(ROOT / "frozen-plan.json")
        assert args.mode in selection["modes"]
        expected_rows = "indexed" if args.mode == "actor" and selection["indexed"] else None
        assert args.score_rows == expected_rows
    refs = read(ROOT / "study.json")["upstream"]
    ek, projector, original = (open_pin(refs[key]) for key in ("ek", "d", "pool"))
    assert not args.trace or args.mode == "reference" and args.panel == "fixed"
    native = "native-trace" if args.trace else "native-v2"
    candidate = original if args.mode == "p" else ROOT / native / "artifact.json"
    if args.panel != "fixed" and args.mode != "p":
        assert open_pin(selection["candidate"]) == candidate
    open_pin(read(candidate)["binary"])
    command = ["--collector-artifact", str(ek), "--host-mode", "D", "--pool-artifact", str(candidate),
               "--pool-mode", "pool", "--pool-direct", "--pool-blocking-reader",
               "--pool-executors", "12", "--pool-slots", "32"]
    if args.skip:
        command += ["--menu-skip", str(args.skip)]
    if args.limit:
        command += ["--limit", str(args.limit)]
    if args.profile or args.trace or args.mode in ("audit", "shadow"):
        command.append("--native-profile")
    measured = args.profile or args.trace or args.mode in ("audit", "shadow")
    env = dict(TP2_MODE="EK", TP3_QUEUE="1", TP3_PROJECTOR=str(projector), TP6_MODE=args.mode,
               TP6_SCORE_PROFILE="1" if measured else "", TP6_SCORE_ROWS=args.score_rows or "",
               TP6_TRACE="1" if args.trace else "")
    args.layout = "Default-12"
    run_campaign(args, root=ROOT, cap=CAP, reserved_storage=400_000_000, expected_limit=args.limit,
                 extra_command=command, extra_environment=env)


if __name__ == "__main__":
    main()
