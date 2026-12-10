"""Run frozen and isolated collectors with the same THROUGHPUT-1 S verifier."""
from argparse import ArgumentParser
from datetime import datetime
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("throughput-1.2")))
from affinity_run import run_campaign
from stability_entry import ASSET, TP1, open_pin, read

ROOT = ASSET / "experiment-logs/throughput-2"


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("job")
    cli.add_argument("mode", help="A frozen collector, O frozen observer, or R/M/E/K/V/T/G mode combination")
    cli.add_argument("panel", choices=("fixed", "holdout", "extension"))
    cli.add_argument("--layout", choices=("Default-12","P1","P4"), default="Default-12")
    cli.add_argument("--menus", type=int)
    cli.add_argument("--menu-skip", type=int, default=0)
    cli.add_argument("--limit", type=int)
    cli.add_argument("--profile", action="store_true")
    cli.add_argument("--shadow", action="store_true")
    cli.add_argument("--operators", action="store_true")
    cli.add_argument("--no-probe", action="store_true")
    cli.add_argument("--build", default="build-v1")
    cli.add_argument("--deadline", type=datetime.fromisoformat, required=True)
    args = cli.parse_args()
    assert args.mode in ("A","O") or args.mode and set(args.mode) <= set("RMEKVTG")
    assert args.mode != "A" or not args.profile
    assert args.mode not in ("A","O") or not args.shadow
    assert not args.limit or args.panel in ("fixed","holdout") and 6<=args.limit<=144 and args.limit%6==0
    assert args.menu_skip>=0 and (not args.menu_skip or args.menus)
    cmd=[]
    env={"TP2_MODE":"R" if args.mode in ("A","O") else args.mode}
    env["TP2_DIFF_DIR"]=str(ROOT / args.job)
    if args.profile:
        cmd.append("--native-profile")
    if args.shadow:
        env["TP2_SHADOW"]="1"
    if args.operators:
        assert args.profile and args.mode not in ("A","O")
        env["TP2_OPERATORS"]="1"
    if args.limit:
        cmd += ["--limit",str(args.limit)]
    if args.menu_skip:
        cmd += ["--menu-skip",str(args.menu_skip)]
    if args.mode != "A":
        assert args.build.isascii() and args.build.replace("-", "").isalnum()
        artifact = TP1 / "o96-build-v3/artifact.json" if args.mode == "O" else ROOT / args.build / "artifact.json"
        open_pin(read(artifact)["binary"])
        cmd += ["--collector-artifact",str(artifact)]
    run_campaign(args, root=ROOT, cap=3_000_000_000, reserved_storage=650_000_000,
                 expected_limit=args.limit, extra_command=cmd, extra_environment=env, probe=not args.no_probe)


if __name__ == "__main__":
    main()
