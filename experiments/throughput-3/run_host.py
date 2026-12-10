"""Run S/EK FULL with a frozen or isolated research host and publication path."""
from argparse import ArgumentParser
from datetime import datetime
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name("throughput-1.2")))
from affinity_run import run_campaign
from stability_entry import ASSET, open_pin, read

ROOT=ASSET/"experiment-logs/throughput-3"
TP2=ROOT.with_name("throughput-2")


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("job")
    parser.add_argument("mode",choices=("A","P","Q","B","C","D","E","F"))
    parser.add_argument("panel",choices=("fixed","holdout","extension"))
    parser.add_argument("--layout",choices=("Default-12","Default-4","P1"),default="Default-12")
    parser.add_argument("--menus",type=int)
    parser.add_argument("--menu-skip",type=int,default=0)
    parser.add_argument("--limit",type=int)
    parser.add_argument("--no-probe",action="store_true")
    parser.add_argument("--queue",type=int,default=2)
    parser.add_argument("--projector",default="projector-v3")
    parser.add_argument("--eval-shadow",action="store_true")
    parser.add_argument("--deadline",type=datetime.fromisoformat,required=True)
    args=parser.parse_args()
    assert not args.limit or (args.panel in ("fixed","holdout") and 6<=args.limit<=144 and args.limit%6==0)
    assert args.menu_skip>=0 and (not args.menu_skip or args.menus)
    assert 1<=args.queue<=8
    assert args.projector.isascii() and args.projector.replace("-", "").isalnum()
    assert not args.eval_shadow or args.mode=="F"
    selection=read(TP2/"selection.json")
    artifact=TP2/selection["build"]/"artifact.json"
    open_pin(read(artifact)["binary"])
    cmd=["--collector-artifact",str(artifact)]
    if args.mode!="A":
        cmd += ["--host-mode",args.mode]
    if args.limit:
        cmd += ["--limit",str(args.limit)]
    if args.menu_skip:
        cmd += ["--menu-skip",str(args.menu_skip)]
    environment={"TP2_MODE":selection["mode"],"TP3_QUEUE":str(args.queue)}
    if args.eval_shadow:
        environment["TP3_EVAL_SHADOW"]="1"
    if args.mode in ("C","D","E","F","Q"):
        manifest=ROOT/args.projector/"artifact.json"
        open_pin(read(manifest)["binary"])
        environment["TP3_PROJECTOR"]=str(manifest)
    run_campaign(args,root=ROOT,cap=3_000_000_000,reserved_storage=120_000_000,expected_limit=args.limit,
                 extra_command=cmd,extra_environment=environment,
                 probe=not args.no_probe)


if __name__=="__main__":
    main()
