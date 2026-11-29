"""Replay the archived design in a new output directory."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import json
import hashlib

here=Path(__file__).resolve().parent
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=False)
env=os.environ|dict(D1_OUTPUT=str(out))
archive=here/"evidence"
for key in ("train","dev","confirm","ood"):
    shutil.copyfile(archive/(key+"-roots.gz"),out/(key+"-roots.gz"))
p=json.loads((archive/"freeze.json").read_bytes())
exe=here.parents[2]/"core-d1-build/target/release/d1.exe"
digest=hashlib.sha256(exe.read_bytes()).hexdigest()
if digest!=p["exe"]:
    if "--rebuilt" not in sys.argv:raise ValueError("New compiler/build identity. Pass --rebuilt to record it.")
    p["archived_exe"]=p["exe"];p["exe"]=digest
(out/"freeze.json").write_text(json.dumps(p))
for cmd in (["data.py","produce"],["fit.py","formal"],["score.py"],["diagnose.py"],["audit.py"],["v2.py"],["v2_metrics.py"],["figure.py"],["curves.py"]):
    subprocess.run([sys.executable,"-B",here/cmd[0],*cmd[1:]],env=env,check=True)
