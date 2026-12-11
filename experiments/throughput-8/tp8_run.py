"""Run one isolated search arm in the existing Q/S/D FULL scheduler."""
from argparse import ArgumentParser
from datetime import datetime

from tp8_build import CAP, DISPATCH_END, Q, ROOT, S, open_pin, read, now
from tp8_panel import FIXED, HELD
from tp6_config import POLICY, run_campaign, sha

ARMS=("o96","o64","early-c32","o32")


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("job")
    cli.add_argument("arm",choices=ARMS)
    cli.add_argument("panel",choices=("fixed","holdout","natural","mechanism","specialty"))
    cli.add_argument("--input")
    cli.add_argument("--limit",type=int)
    cli.add_argument("--build",default="native-q8-final")
    cli.add_argument("--proof",default="verifier-s8-final")
    cli.add_argument("--profile",choices=("off","counts","root"),default="counts")
    cli.add_argument("--deadline",type=datetime.fromisoformat,default=DISPATCH_END)
    args=cli.parse_args()
    assert all(k.isascii() and k.replace("-", "").isalnum() for k in (args.job,args.build,args.proof))
    assert args.deadline.tzinfo and now()<args.deadline
    original=args.panel
    args.menus=0
    refs=read(ROOT.with_name("throughput-6")/"study.json")
    assert refs["policy"]==sha(POLICY)
    upstream=refs["upstream"]
    ek,d=(open_pin(upstream[key]) for key in ("ek","d"))
    candidate=ROOT/args.build/"artifact.json"
    open_pin(read(candidate)["binary"])
    assert open_pin(read(candidate)["parent"])==Q
    command=["--collector-artifact",str(ek),"--host-mode","D","--pool-artifact",str(candidate),"--pool-mode","pool",
             "--pool-direct","--pool-blocking-reader","--pool-executors","12","--pool-slots","32"]
    if original in ("natural","mechanism"):
        proof=ROOT/args.proof/"artifact.json"
        open_pin(read(proof)["binary"])
        assert open_pin(read(proof)["parent"])==S/"artifact.json"
        command += ["--study-proof-artifact",str(proof)]
    panels={"fixed":FIXED,"holdout":HELD,"natural":ROOT/"natural-approved/panel.json.gz"}
    if args.input:
        assert args.input.isascii() and args.input.replace("-", "").isalnum()
        panel=ROOT/args.input/"panel.json.gz"
    else:
        panel=panels[original]
    expected=len(read(panel)["cases"])
    if args.limit:
        assert 1<=args.limit<=expected
        expected=args.limit
        command += ["--limit",str(args.limit)]
    if args.profile!="off":
        command.append("--native-profile")
    env=dict(TP2_MODE="EK",TP3_QUEUE="1",TP3_PROJECTOR=str(d),TP6_MODE="actor",TP6_SCORE_ROWS="indexed",
             TP6_SCORE_PROFILE="1" if args.profile!="off" else "",TP6_TRACE="",TP71_TRACE="1" if args.profile=="root" else "",
             TP71_QUEUE="1",TP8_ARM=args.arm,TP8_AUDIT="1")
    args.layout="Default-12"
    args.panel="study"
    command += ["--study-panel",str(panel)]
    run_campaign(args,root=ROOT,cap=CAP,reserved_storage=500_000_000,expected_limit=expected,
        extra_command=command,extra_environment=env)


if __name__=="__main__":
    main()
