"""Time-box the layout probes under the original survey deadline."""
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p.parent/"Curriculum"))
from night import launch
root=p.parents[2];out=p.parents[1]/"experiments/m1-rep-6"
start=json.loads((out/"survey.json").read_bytes())["started"]
records=[]
for script,arm in [("packing_trial","R0"),("packing_trial","R3"),("packing_trial","compile"),
                   ("pipeline_trial","R0"),("pipeline_trial","R3")]:
    remaining=start+22.5*60-time.time()
    if remaining<25:break
    budget=min(remaining,65 if arm=="compile" else 220)
    folder=root/"rep6-work/survey"/f"bound-{script}-{arm}"
    code=launch(SimpleNamespace(out=folder,wall_seconds=budget),[],[sys.executable,"-B",p/(script+".py"),arm])
    rec=json.loads(max(folder.glob("invocation-*.json")).read_bytes())
    records.append(dict(script=script,arm=arm,code=code,report=rec))
    (out/"survey-followup.json").write_text(json.dumps(dict(started=start,elapsed_s=time.time()-start,records=records)),encoding="utf8")
