"""Harvest unassisted frozen-policy runs and retain all physical encounter entrances."""
import time
from config import *
from common import pool, run

def historical():
    # reserve imports the actual night checkpoint reader; use the project's torch runtime.
    # NightResults imports its own 'course' module, before BossCourse's namesake.
    sys.path.insert(0,str(REPO/"engine/NightResults"))
    from confirm import NIGHT, groups_for, read_checkpoint
    groups=groups_for(read_checkpoint(NIGHT/"latest.pt")["state"],final_bank=True)
    rows={r["id"]:r for group in groups.values() for part in group.values() for r in part}
    for r in read(OLD/"course-roots.json.gz"):rows[r["id"]]=r
    for r in rows.values():
        parent=r.get("donor_parent")
        if parent and parent in rows:assert rows[parent]["seed"]==r["seed"]
        r.setdefault("origin","legal-continuation" if parent else "direct")
        r.setdefault("ancestor",parent or f"world/{r['seed']}")
        r.setdefault("stock","night")
        r.setdefault("assist",False);r.setdefault("history",[])
    write(OUT/"existing.json.gz",list(rows.values()))
    print(len(rows),len({r["seed"] for r in rows.values()}),flush=True)

def harvest():
    freeze()
    folder=OUT/"worlds"
    folder.mkdir(exist_ok=True)
    with pool("latest","harvest",exe=EXE,n=8,work=OUT/"scratch") as workers:
        for start in range(FIRST,FIRST+4096,64):
            path=folder/f"{start}.json.gz"
            if path.exists():continue
            tick=time.perf_counter()
            jobs=[dict(task="A",seed=s,rng=s,sample=False,assist=False,local=True,
                       prune=True,upgrade=True,temperature=1.5,record_roots=True,eval=True)
                  for s in range(start,start+64)]
            records=[]
            for j,r in zip(jobs,run(workers,jobs),strict=True):
                assert not r["interventions"]  # Completed entrances before a navigation stop remain replayable.
                records.append(dict(seed=j["seed"],entries=r.get("entries",[]),tape=r.get("tape",[]),
                                    status=r["status"],hash=r["actions_hash"],steps=r["steps"]))
            write(path,dict(seconds=time.perf_counter()-tick,worlds=records))
            if (start-FIRST)%512==0:print(start+64-FIRST,"worlds",flush=True)

if __name__=="__main__":
    historical() if sys.argv[1]=="historical" else harvest()
