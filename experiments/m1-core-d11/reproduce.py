"""Re-run in a new destination. The archived experiment remains read-only."""
import os
from pathlib import Path
import subprocess
import sys
import json

here=Path(__file__).resolve().parent
root=here.parents[1]
target=Path(sys.argv[1]).resolve()
target.mkdir(parents=True,exist_ok=False)
env=os.environ|dict(D11_OUTPUT=str(target),D11_WORKERS="4")
def run(file,*args):
    subprocess.run([sys.executable,"-B",here/file,*args],env=env,check=True)
def approved(name):
    return json.loads((target/name).read_text())["approved"]

if not (root.parent/"core-d11-build/target/release/enemy_export.exe").exists():
    subprocess.run(["powershell","-ExecutionPolicy","RemoteSigned","-File",here/"build.ps1"],check=True)
for script in ("catalog.py","verify_rules.py","feature_checks.py","history_check.py"):run(script)
run("produce.py","pilot");run("spawn_check.py");run("learn.py","pilot");run("produce.py","freeze")
for stage in ("first","dev","confirm"):run("produce.py",stage)
run("learn.py","first");run("budget.py","gate")
if approved("extension-decision.json"):
    run("produce.py","extension");run("large_gate.py")
    run("learn.py","extension")
    if approved("capacity-decision.json"):run("learn.py","large")
for script in ("verify_data.py","replay_checks.py","evaluate.py","panel_summary.py","regression.py","summarize.py","figure.py"):
    run(script)
run("budget.py","ledger")
