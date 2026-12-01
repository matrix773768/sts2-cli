"""Finalize locked evidence in dependency order, including recovery checks for all arms."""
import json
import sys
import subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=HERE.parents[1]/"experiments/m1-rep-6b"
def run(name,*args,output=False):
    cmd=[sys.executable,"-B",str(HERE/name),*map(str,args)]
    if output:return json.loads(subprocess.check_output(cmd))
    print("START",name,flush=True);subprocess.run(cmd,check=True)
if __name__=="__main__":
    for name in ("lock.py","confirm.py","curves.py","paired_replay.py","analysis.py"):run(name)
    audit={}
    manifest=json.loads((OUT/"archives.json").read_bytes())["arms"]
    for arm in manifest:
        for point in ("hold","formal-first-end","phase1","exit","common","latest"):
            if point not in manifest[arm]:continue
            dst=ROOT/"rep6b-work/recovery-proof"/arm/point
            audit[arm+"/"+point]=run("restore.py",arm,point,dst,output=True)
    (OUT/"recovery.json").write_text(json.dumps(audit,separators=(",",":")),encoding="utf8")
    run("report.py")
