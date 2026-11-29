"""Replay confirmation from a new game and compare every binding and public search estimate."""
import json
import subprocess
import sys
from pathlib import Path
from campaign import E,run
from deployment import Deployment
from value_rust import sha
import gzip

def rows(name):
    return list(map(json.loads,gzip.open(E/name)))

def normalized(row):
    data=json.loads(json.dumps(row))
    data.pop("wall")
    for n in data["notes"]:n.pop("wall",None)
    return data

def main():
    exe=Path(sys.argv[1]).resolve()
    frozen=json.loads((E/"final/freeze.json").read_bytes())
    binary_sha=sha(exe)
    if binary_sha!=frozen["engine"] and "--compare-rebuild" not in sys.argv[2:]:
        raise ValueError("Separate build identity; use --compare-rebuild to compare trajectories.")
    rs=rows("final/confirm-v2.jsonl.gz")
    chosen=[]
    for mode in ("exact","mc"):
        chosen.append(next(r for r in rs if r not in chosen and any(n.get("mode")==mode and n["ref"]!=n["i"] for n in r["notes"])))
    actor=Deployment(json.loads(subprocess.check_output([exe,"ids"])),8)
    result=[]
    for r in chosen:
        rr=run(exe,actor,"v2",r["seed"])
        assert normalized(rr)==normalized(r)
        result.append(dict(seed=r["seed"],actions=len(r["actions"]),status=r["status"],wall=rr["wall"]))
    receipt=E/"final/replay.json"
    if binary_sha==frozen["engine"] and not receipt.exists():
        receipt.write_text(json.dumps(result,indent=1))
    print(json.dumps(dict(binary_sha=binary_sha,frozen_binary=binary_sha==frozen["engine"],replayed=result)))
if __name__=="__main__":main()

