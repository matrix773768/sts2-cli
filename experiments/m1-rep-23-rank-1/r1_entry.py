"""RANK-1 clock and supervised Windows Job entry."""
from argparse import ArgumentParser
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
RANK0_CODE = HERE.with_name("m1-rep-23-rank-0")
sys.path.insert(0,str(RANK0_CODE))
from rank_job import ASSET, POLICY, REPO, ROOT as RANK0, open_pin, output, pin, read, save, sha

ROOT = ASSET/"experiment-logs/rep23-rank-1"
RANK02 = ASSET/"experiment-logs/rep23-rank-0.2"
BASE = "b9d96187e80269540e8d3be60bcb30c324fa02b6"
LOCAL = timezone(timedelta(hours=8))
NATURAL = tuple(range(4032310000,4032310512))
MODULES = ("r1_plan","r1_native","r1_model","r1_eval","r1_wire","r1_play","r1_progress","r1_pack","r1_breadth")


def clock():
    recovery=ROOT/"recovery-intake-v1/clock.json"
    return read(recovery if recovery.is_file() else ROOT/"clock.json")


def git(*args):
    return subprocess.check_output(["git",*args],cwd=REPO,text=True).strip()


def initialize(started):
    assert git("rev-parse","HEAD")==BASE
    assert git("branch","--show-current")=="research/m1-rep-9d2a"
    day = datetime.fromisoformat(started)
    assert day.tzinfo and timedelta() <= datetime.now(LOCAL)-day < timedelta(minutes=30)
    parent = REPO/"experiments/m1-rep-23-rank-0.2"
    archive=read(parent/"archive.json")
    assert archive["policy"]==sha(POLICY) and archive["audited"]["formal"]["FULL"]==4440
    study=read(RANK02/"formal-compare-v3/natural.json")
    assert study["groups"]["all"]["efficiency_ci"][2][0] < 1
    policy=read(POLICY)
    assert policy["id"]=="B2-NBC" and policy["outside_identity"]==dict(card_reward="B-XL@32000",other="REP-5")
    ROOT.mkdir(parents=True,exist_ok=False)
    timings={key:(day+timedelta(minutes=mins)).isoformat() for key,mins in
             dict(midpoint=150,production_end=360,fit_latest=375,confirm_end=455,hard=480).items()}
    save(ROOT/"clock.json",dict(base=BASE,started=day.isoformat(),**timings))
    save(ROOT/"identity.json",dict(base=BASE,policy=sha(POLICY),
         parent_archive_sha=sha(parent/"archive.json"),parent_results_sha=sha(REPO/"docs/m1-rep-23-rank-0.2-results.md"),
         sampling="Native-CRN",allocation="fixed",coupled_efficiency=study["groups"]["all"]["efficiency"][2],
         coupled_ci=study["groups"]["all"]["efficiency_ci"][2],
         inherited="v0.113.0 Ironclad A10 NoSL",natural=[NATURAL[0],len(NATURAL)]))
    print(clock(),flush=True)


def main():
    if len(sys.argv)==3 and sys.argv[1]=="initialize":
        initialize(sys.argv[2])
        return 0
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("id")
    parser.add_argument("module",choices=MODULES)
    parser.add_argument("--minutes",type=float,default=30)
    parser.add_argument("--boundary",choices=("production_end","fit_latest","confirm_end","hard"),default="hard")
    parser.add_argument("--replay",action="store_true")
    argv=sys.argv[1:]
    cut=argv.index("--") if "--" in argv else len(argv)
    args=parser.parse_args(argv[:cut])
    assert args.id.isascii() and args.id.replace("-","").isalnum()
    limit=datetime.now(LOCAL)+timedelta(minutes=args.minutes)
    if args.replay:
        assert (HERE/"archive.json").is_file() and args.id.startswith("replay-")
    until=limit if args.replay else min(limit,datetime.fromisoformat(clock()[args.boundary]))
    assert until>datetime.now(LOCAL)
    root=ROOT/args.id
    tmp=root/"tmp"
    tmp.mkdir(parents=True,exist_ok=False)
    os.environ.update(RANK0_OUTPUT=str(root),FAST1_DEADLINE=until.isoformat(),TMP=str(tmp),TEMP=str(tmp))
    import guard
    guard.HERE,guard.OUT,guard.RAW=HERE,root,root
    return guard.supervise(args.module,argv[cut+1:])


if __name__=="__main__":
    raise SystemExit(main())
