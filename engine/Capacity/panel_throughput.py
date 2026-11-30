"""Use retained model references, write each repeat to the REP-3D ledger."""
import argparse
from pathlib import Path
import shutil
from throughput import EXP, OUT, SCRATCH, WORK, prior
import json
import subprocess

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("label")
    p.add_argument("exe",type=Path)
    args=p.parse_args()
    prior.pin(prior.cores()[0])
    root=SCRATCH/"panel"
    (root/"m1-rep-0").mkdir(exist_ok=True,parents=True)
    (root/EXP.name).mkdir(exist_ok=True)
    shutil.copyfile(EXP.parent/"m1-rep-0/panel.json",root/"m1-rep-0/panel.json")
    trials=[]
    for _ in range(3):
        subprocess.run([args.exe,"verify",root,WORK],check=True)
        trial=json.loads((root/EXP.name/"native.json").read_bytes())
        trials.append({k:trial[k] for k in ("A2","B2","C+2","C+2-one","peak_live_rust_heap_bytes")})
        prior.save(OUT/("panel-"+args.label+".json"),trials)
