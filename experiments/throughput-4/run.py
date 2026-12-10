"""Run frozen and pooled FULL experiments under the inherited Windows supervisor."""
from argparse import ArgumentParser
from datetime import datetime
from state import CAP, ROOT, WORK_END, now, open_pin, read
from affinity_run import run_campaign


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("job")
    cli.add_argument("mode", choices=("baseline", "pool", "shared", "compact"))
    cli.add_argument("panel", choices=("fixed", "holdout", "extension"))
    cli.add_argument("--layout", choices=("Default-12", "Default-8", "Default-4", "PE12"), default="Default-12")
    cli.add_argument("--menus", type=int)
    cli.add_argument("--menu-skip", type=int, default=0)
    cli.add_argument("--limit", type=int)
    cli.add_argument("--executors", type=int, default=8)
    cli.add_argument("--slots", type=int, default=16)
    cli.add_argument("--build", default="native-v3")
    cli.add_argument("--deadline", type=datetime.fromisoformat, default=WORK_END)
    cli.add_argument("--no-probe", action="store_true")
    cli.add_argument("--audit-actor", action="store_true")
    cli.add_argument("--force-migration", action="store_true")
    cli.add_argument("--direct",action="store_true")
    cli.add_argument("--blocking-reader",action="store_true")
    cli.add_argument("--native-p",action="store_true")
    cli.add_argument("--score-shadow", action="store_true")
    cli.add_argument("--score-capture",type=int,default=0)
    args = cli.parse_args()
    assert now() < args.deadline <= WORK_END
    assert not args.limit or (args.panel != "extension" and 6 <= args.limit <= 144 and args.limit % 6 == 0)
    assert args.menu_skip >= 0 and (not args.menu_skip or args.menus)
    assert 1 <= args.executors <= 16 and args.executors <= args.slots <= 64
    assert not (args.score_shadow or args.score_capture) or args.mode in ("shared","compact")
    assert not args.direct or args.mode!="baseline"
    assert not args.blocking_reader or args.direct
    assert not args.native_p or args.mode!="baseline"
    assert args.layout!="PE12" or args.mode=="baseline"
    assert 0<=args.score_capture<=512
    assert args.build.isascii() and args.build.replace("-", "").isalnum()
    study = read(ROOT / "study.json")
    base = open_pin(study["ek_manifest"])
    projector = open_pin(study["d_manifest"])
    open_pin(read(projector)["binary"])
    command = ["--collector-artifact", str(base), "--host-mode", "D"]
    env = {"TP2_MODE": "EK", "TP3_QUEUE": "1", "TP3_PROJECTOR": str(projector)}
    if args.limit:
        command += ["--limit", str(args.limit)]
    if args.menu_skip:
        command += ["--menu-skip", str(args.menu_skip)]
    if args.mode != "baseline":
        candidate = ROOT / args.build / "artifact.json"
        open_pin(read(candidate)["binary"])
        if args.mode in ("shared","compact"):
            stage="pool-blocking-stage.json" if args.blocking_reader else "pool-direct-stage.json" if args.direct else "pool-stage.json"
            assert read(ROOT/stage)["artifact"] == read(candidate)["binary"]
        command += ["--pool-artifact", str(candidate), "--pool-mode", args.mode,
                    "--pool-executors", str(args.executors), "--pool-slots", str(args.slots)]
        if args.direct:
            command += ["--pool-direct"]
        if args.blocking_reader:
            command += ["--pool-blocking-reader"]
        if args.native_p:
            command += ["--pool-native-p"]
    if args.audit_actor:
        env["TP4_ACTOR_SHADOW"] = "1"
    if args.force_migration:
        env["TP4_FORCE_MIGRATION"] = "1"
    if args.score_shadow:
        env["TP4_SCORE_SHADOW"] = "1"
    if args.score_capture:
        env["TP4_SCORE_CAPTURE"] = str(args.score_capture)
    run_campaign(args, root=ROOT, cap=CAP, reserved_storage=1_500_000_000,
                 expected_limit=args.limit, extra_command=command, extra_environment=env, probe=not args.no_probe)


if __name__ == "__main__":
    main()
