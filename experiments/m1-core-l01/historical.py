"""Read only frozen public exports; replay two preselected historical V2 worlds."""
import gzip
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE/"evidence"
CORE = HERE.parents[1]
sys.path.insert(0,str(HERE.parent/"m1-core6b2"))
from branch import Actor, portfolio, s
from common6 import read, sha

def main():
    start = time.perf_counter()
    old = HERE.parent/"m1-core6b2/evidence"
    selection = read(old/"selection.json")
    assert sha(old/"confirm.gz") == selection["panel_sha"]
    jobs = json.load(gzip.open(old/"confirm.gz"))
    work = CORE/"logs/core-l01"
    work.mkdir(parents=True,exist_ok=True)
    jobfile = work/"replay-jobs.json"
    jobfile.write_text(json.dumps(jobs[:2]))
    actor = Actor("v2")
    assert actor.identity("tactical",32)["id"] == selection["policies"]["v2"]
    s.hot.Models=lambda:actor
    s.hot.portfolio=portfolio
    folder=work/("replay-"+str(time.time_ns()))
    s.hot.run(folder,None,"tactical",32,jobfile)
    old_rows=read(old/"confirm-v2-0.json")["rows"]
    matched=[]
    for row,ref in zip(map(json.loads,gzip.open(folder/"natural.jsonl.gz")),old_rows[:2],strict=True):
        result=dict(family=row["family"],seed=row["seed"],steps=row["actual_steps"],status=row["status"],
                    end=row["terminal"]["hp"] if row["terminal"] else None)
        assert all(ref[k]==v for k,v in result.items())
        matched.append(result)
    out=dict(worlds=matched,host=read(folder/"ledger.json")["policy"],elapsed=time.perf_counter()-start)
    (OUT/"h5-replay.json").write_text(json.dumps(out,indent=2))
if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    main()
