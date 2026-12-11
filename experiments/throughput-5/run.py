"""Run frozen P or the unified scheduler inside the same FULL supervisor."""
from argparse import ArgumentParser
from datetime import datetime

from tp5_config import CAP, ROOT, WORK_END, initialize, now, open_pin, read
from affinity_run import run_campaign


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("job")
    cli.add_argument("mode",nargs="?",choices=("baseline","pool","unified"))
    cli.add_argument("panel",nargs="?",choices=("fixed","holdout","extension"))
    cli.add_argument("--menus",type=int)
    cli.add_argument("--skip",type=int,default=0)
    cli.add_argument("--limit",type=int)
    cli.add_argument("--slots",type=int,choices=(12,24,32,64),default=24)
    cli.add_argument("--deadline",type=datetime.fromisoformat,default=WORK_END)
    cli.add_argument("--actor-check",action="store_true")
    cli.add_argument("--actor-profile",action="store_true")
    cli.add_argument("--trace",action="store_true")
    cli.add_argument("--migrate",action="store_true")
    args=cli.parse_args()
    if args.job=="initialize":
        initialize()
        return
    assert now()<args.deadline<=WORK_END and args.mode and args.panel
    assert not args.skip or args.panel=="extension"
    assert not args.limit or (args.panel!="extension" and 6<=args.limit<=144 and args.limit%6==0)
    assert not args.trace or args.mode=="unified"
    args.layout="Default-12"
    study=read(ROOT/"study.json")["upstream"]
    ek,projector=(open_pin(study[key]) for key in ("ek","d"))
    open_pin(read(projector)["binary"])
    command=["--collector-artifact",str(ek),"--host-mode","D"]
    env={"TP2_MODE":"EK","TP3_QUEUE":"1","TP3_PROJECTOR":str(projector)}
    if args.skip:
        command+=["--menu-skip",str(args.skip)]
    if args.limit:
        command+=["--limit",str(args.limit)]
    if args.actor_check:
        env["TP4_ACTOR_SHADOW"]="1"
        env["TP2_SHADOW"]="1"
    if args.migrate:
        env["TP4_FORCE_MIGRATION"]="1"
    if args.actor_profile:
        command.append("--native-profile")
    if args.mode!="baseline":
        candidate=open_pin(study["pool"])
        open_pin(read(candidate)["binary"])
        slots=args.slots if args.mode=="unified" else 32
        command+=["--pool-artifact",str(candidate),"--pool-mode","pool","--pool-direct","--pool-blocking-reader",
                  "--pool-executors","12","--pool-slots",str(slots)]
        if args.mode=="unified":
            command+=["--unified",str(slots)]
            if args.trace:
                command.append("--unified-trace")
    run_campaign(args,root=ROOT,cap=CAP,reserved_storage=150_000_000,expected_limit=args.limit,
                 extra_command=command,extra_environment=env)


if __name__=="__main__":
    main()
