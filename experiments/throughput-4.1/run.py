"""Bounded replay of the frozen THROUGHPUT-4 backends on new scheduling Jobs."""
from argparse import ArgumentParser
from datetime import datetime, timedelta
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("throughput-4")))
from state import ASSET, POLICY, ROOT as PREVIOUS, now, open_pin, pin, read, save, sha
from affinity_run import run_campaign

ROOT = PREVIOUS.with_name("throughput-4.1")
BASE = "16d53f6788b77603cf948b6289a9abbda9cc5dff"
START = datetime.fromisoformat("2026-12-11T10:09:12+08:00")
END = START + timedelta(minutes=30)
CAP = 1_000_000_000


def initialize():
    assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==BASE
    assert now()<END
    official = read(PREVIOUS/"study.json")
    assert official["policy"] == sha(POLICY)
    plan = read(PREVIOUS/"production-plan.json")
    candidate = open_pin(plan["candidate"])
    open_pin(read(candidate)["binary"])
    artifacts = [official["ek_manifest"], official["d_manifest"], *official["assets"].values(), plan["candidate"]]
    for ref in artifacts:
        open_pin(ref)
    ROOT.mkdir(exist_ok=False)
    power = subprocess.check_output(["powercfg","/GETACTIVESCHEME"],encoding="utf-8",errors="replace").strip()
    save(ROOT/"study.json",dict(base=BASE, started=START.isoformat(),deadline=END.isoformat(),
         free=shutil.disk_usage(ASSET).free,cap=CAP,power_plan=power,policy=sha(POLICY),
         controls=artifacts,predecessor_plan=pin(PREVIOUS/"production-plan.json"),settings=plan))


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("job")
    cli.add_argument("mode",nargs="?",choices=("baseline","pool"))
    cli.add_argument("panel",nargs="?",choices=("fixed","extension"))
    cli.add_argument("--layout", choices=("Default-12","PE12"), default="Default-12")
    cli.add_argument("--menus",type=int)
    cli.add_argument("--skip",type=int,default=0)
    cli.add_argument("--native-p",action="store_true")
    cli.add_argument("--deadline",type=datetime.fromisoformat,default=END-timedelta(minutes=4))
    args=cli.parse_args()
    if args.job=="initialize":
        initialize()
        return
    assert now()<args.deadline<END
    assert args.mode and args.panel and (args.skip==0 or args.panel=="extension")
    assert args.mode=="baseline" or args.layout=="Default-12"
    assert not args.native_p or args.mode=="pool"
    study=read(ROOT/"study.json")
    ek,d,*_=study["controls"]
    ek_path=open_pin(ek)
    projector=open_pin(d)
    open_pin(read(projector)["binary"])
    command=["--collector-artifact",str(ek_path),"--host-mode","D"]
    env={"TP2_MODE":"EK","TP3_QUEUE":"1","TP3_PROJECTOR":str(projector)}
    if args.skip:
        command+=["--menu-skip",str(args.skip)]
    if args.mode=="pool":
        plan=study["settings"]
        assert plan["direct"] and plan["blocking"]
        candidate=open_pin(plan["candidate"])
        open_pin(read(candidate)["binary"])
        command+=["--pool-artifact",str(candidate),"--pool-mode","pool","--pool-direct","--pool-blocking-reader",
                  "--pool-executors",str(plan["executors"]),"--pool-slots",str(plan["slots"])]
        if args.native_p:
            command+=["--pool-native-p"]
    run_campaign(args,root=ROOT,cap=CAP,reserved_storage=40_000_000,
                 extra_command=command,extra_environment=env)


if __name__=="__main__":
    main()
