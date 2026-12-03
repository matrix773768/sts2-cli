"""Replay one archived NoSL victory in a fresh native worker process."""
import argparse
from night_inputs import *

def verify(path,receipt=False):
    d=zipped(path);ref=d.get("policy",d.get("model"));folder=assets.verify(ref).parent
    assert assets.verify(d["native"])==EXE and assets.verify(d["outside"])==OUTSIDE/"capacity.bin"
    frozen=d["original"]
    recorded=d["independent"] if "independent" in d else d["replays"][0]
    job=d.get("protocol",d.get("job"))
    assert job["task"]=="A" and not job["assist"] and not job.get("prefix") and not job.get("pct") and not job.get("force")
    assert frozen["status"]=="Victory" and not frozen["interventions"]
    assert recorded["status"]=="Victory" and not recorded["interventions"] and len(recorded["tape"])==frozen["steps"]
    with workers(folder,1) as w:r=rows(w,[dict(job,record_roots=True)])[0]
    assert r["status"]=="Victory" and not r["interventions"] and r["tape"]==recorded["tape"] and r["actions_hash"]==frozen["actions_hash"]
    path=path.resolve()
    evidence=assets.entry(path) if path.is_relative_to(assets.ROOT) else dict(file=path.name,sha256=assets.sha(path))
    result=dict(seed=r["seed"],weight=ref["sha256"],status=r["status"],interventions=r["interventions"],legal_steps=r["steps"],
                passed=r["pass"],actions_hash=r["actions_hash"],tape_equal=True,evidence=evidence)
    if receipt:save(LOG/"independent-verifications"/(path.name+".json"),result)
    print(json.dumps(result))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("evidence",type=Path);p.add_argument("--receipt",action="store_true")
    a=p.parse_args();verify(a.evidence,a.receipt)
