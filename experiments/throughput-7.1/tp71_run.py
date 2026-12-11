"""Exercise X and the isolated queue executor on the existing FULL campaign."""
from argparse import ArgumentParser
from datetime import datetime
import sys

from tp71_build import OLD, ROOT, now, open_pin, read
from tp6_config import POLICY, run_campaign, sha

DEADLINE=datetime.fromisoformat("2026-12-11T17:41:19+08:00")
CAP=1_500_000_000


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("job")
    cli.add_argument("arm",choices=("x","q","diagnose","meter-q"))
    cli.add_argument("panel",choices=("fixed","holdout","extension"))
    cli.add_argument("--build",default="native-v1")
    cli.add_argument("--limit",type=int)
    cli.add_argument("--menus",type=int)
    cli.add_argument("--skip",type=int,default=0)
    cli.add_argument("--shadow",action="store_true")
    cli.add_argument("--deadline",type=datetime.fromisoformat,default=DEADLINE)
    args=cli.parse_args()
    assert args.build.isascii() and args.build.replace("-","").isalnum()
    assert now()<args.deadline and args.deadline.tzinfo is not None
    assert (args.panel=="extension")==bool(args.menus)
    assert not args.limit or (args.panel=="fixed" and 12<=args.limit<=144 and args.limit%6==0)
    assert args.arm not in ("diagnose","meter-q") or args.panel=="fixed"
    assert not args.shadow or args.panel=="fixed"
    locked=read(OLD/"study.json")
    assert sha(POLICY)==locked["policy"]
    refs=locked["upstream"]
    ek,projector=(open_pin(refs[key]) for key in ("ek","d"))
    historical=open_pin(read(OLD/"frozen-plan.json")["candidate"])
    candidate=historical if args.arm=="x" else ROOT/args.build/"artifact.json"
    artifact=read(candidate)
    if args.arm!="x":
        assert open_pin(artifact["parent"])==historical
    open_pin(artifact["binary"])
    command=["--collector-artifact",str(ek),"--host-mode","D","--pool-artifact",str(candidate),"--pool-mode","pool",
             "--pool-direct","--pool-blocking-reader","--pool-executors","12","--pool-slots","32"]
    if args.limit:
        command+=["--limit",str(args.limit)]
    if args.skip:
        command+=["--menu-skip",str(args.skip)]
    profile=args.arm in ("diagnose","meter-q")
    if profile:
        command.append("--native-profile")
    env=dict(TP2_MODE="EK",TP3_QUEUE="1",TP3_PROJECTOR=str(projector),TP6_MODE="actor",TP6_SCORE_ROWS="indexed",
             TP6_SCORE_PROFILE="1" if profile else "", TP6_TRACE="",
             TP71_TRACE="1" if args.arm=="diagnose" else "", TP71_QUEUE="1" if args.arm in ("q","meter-q") else "")
    if args.shadow:
        env.update(TP4_ACTOR_SHADOW="1",TP2_SHADOW="1")
    args.layout="Default-12"
    run_campaign(args,root=ROOT,cap=CAP,reserved_storage=275_000_000,expected_limit=args.limit,
                 extra_command=command,extra_environment=env)


if __name__=="__main__":
    main()
