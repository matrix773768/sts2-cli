"""Replay sealed prefixes or independently compare full runs without replacing evidence."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess

from l02_campaign import ARMS, run
from actors import Actors, E, HERE, read, sha

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe",type=Path)
    parser.add_argument("mode",choices=["root","panel"])
    parser.add_argument("--arm",choices=ARMS)
    parser.add_argument("--seed",type=int)
    parser.add_argument("--fight",type=int,default=0,help="zero-based natural battle ordinal")
    args=parser.parse_args()
    exe=args.exe.resolve()
    frozen=read(E/"freeze.json")
    assert all(sha(HERE/k)==v for k,v in frozen["sources"].items())
    actor=Actors(json.loads(subprocess.check_output([exe,"ids"])))
    checked=[]
    for arm in ([args.arm] if args.arm else ARMS):
        for row in json.load(gzip.open(E/f"formal-{arm}.gz")):
            if args.seed is not None and row["seed"]!=args.seed:continue
            if args.mode=="root":
                b=row["battles"][args.fight]
                snap={k:b[k] for k in row["opening"]}
                r,_=run(exe,actor,arm,row["seed"],replay=(b["step"],snap,row["actions"],b["board_sha"]))
                assert r["status"]=="Restored"
                checked.append([arm,row["seed"],b["floor"],b["step"],b["board_sha"]])
            else:
                r,_=run(exe,actor,arm,row["seed"])
                for k in row.keys()-{"wall","infer_s"}:
                    assert r[k]==row[k],(arm,row["seed"],k)
                checked.append([arm,row["seed"],r["status"]])
    assert checked,"no matching seed"
    print(json.dumps(dict(executable=sha(exe),original_binary=sha(exe)==frozen["exe"],checked=checked)))

if __name__=="__main__":
    main()
