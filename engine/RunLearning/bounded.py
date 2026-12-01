"""Enforce an invocation-wide wall deadline, including blocked native workers."""
import argparse
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"Curriculum"))
from night import launch
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--wall-seconds",type=float,required=True)
    args,options=p.parse_known_args()
    if args.wall_seconds<=0: p.error("positive wall budget required")
    sys.exit(launch(args,[],[sys.executable,"-B",here/"train.py","--out",args.out,
                             "--wall-seconds",str(args.wall_seconds),*options]))
