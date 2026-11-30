"""Restore the published run at a complete PPO update boundary in a fresh workspace."""
import gzip
import hashlib
import json
from ppo import EXP,EXE,WORK

def restore():
    manifest=json.loads((EXP/"comparison.json").read_bytes())["archives"]
    targets=[("collector","collector.exe.gz",EXE)]
    targets.extend((m,m+"-checkpoint.pt.gz",WORK/("ppo-"+m)/"latest.pt") for m in ("A","B","P2"))
    for name,file,target in targets:
        raw=gzip.decompress((EXP/file).read_bytes());digest=manifest[name]["raw_sha256"]
        assert hashlib.sha256(raw).hexdigest()==digest,file
        if target.exists():
            if hashlib.sha256(target.read_bytes()).hexdigest()!=digest:
                raise ValueError(f"Different local run at {target}. Restore to a fresh workspace.")
        else:
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open("xb") as f:f.write(raw)
if __name__=="__main__":restore()
