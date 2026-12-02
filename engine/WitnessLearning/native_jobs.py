"""Native evaluation only. The caller chooses a frozen actor; overworld always uses REP-5."""
import os
import shutil
import tempfile
from contextlib import contextmanager
from settings import *
sys.path.insert(0,str(REPO/"engine/WitnessProduction"))
from dataset import Dataset
from config import held_worlds
from common import Workers, fight, run
from events import EVENT_EXE
from replay import script
from archive import record as pack_record
from build import EXE as PACKED_EXE

@contextmanager
def workers(folder=None,n=8,exe=EVENT_EXE,*,scratch=RUN):
    outside=assets.resolve("experiment-logs/rep7b-outside-v1/rep5")
    assert assets.sha(outside/"capacity.bin")==js(REPO/"experiments/m1-rep-7b1-final/checkpoints.json")["outside_rep5_sha256"]
    os.environ["REP6B_OUTSIDE"]=str(outside)
    if folder is None:
        folder=assets.verify(PIN["weights"]).parent
    with tempfile.TemporaryDirectory(dir=scratch,prefix="workers-") as tmp:
        work=Path(tmp)
        for name in ("capacity.bin","capacity.json"):shutil.copyfile(folder/name,work/name)
        w=Workers(exe,REPO/"experiments",work,n)
        try:w.publish();yield w
        finally:w.close()

def history():
    ref=js(REPO/"experiments/m1-rep-8a/config.json")["indices"]["historical"]
    return gz(assets.verify(js(assets.verify(ref))["roots"]))

def fulljob(seed):
    return dict(task="A",seed=seed,rng=seed,sample=False,assist=False,local=True,prune=True,upgrade=True,
                temperature=1.5,eval=True)

def panel(replicate=False):
    import sqlite3,time
    from collections import defaultdict,Counter
    start=time.monotonic()
    locked=set(held_worlds())
    with sqlite3.connect(f"file:{(LIB/'catalog.sqlite').as_posix()}?mode=ro",uri=True) as db:
        locked.update(q[0] for q in db.execute("select distinct world from root"))
    locked.update(map(int,gz(LIB/"world-partitions.json.gz")["worlds"]))
    locked.update(r["seed"] for r in gz(LIB/"existing.json.gz"))
    reservation=js(LIB/"partition.json")
    locked.update(range(reservation["new_world_start"],reservation["new_world_start"]+reservation["new_world_count"]))
    prefix="replication-" if replicate else ""
    begin=3731000000 if replicate else 3730900000
    donors,cap,full_count=(12288,512,1024) if replicate else (4096,40,256)
    seeds=list(range(begin,begin+donors));full=list(range(begin+20000,begin+20000+full_count)) if replicate else list(range(begin+10000,begin+10000+full_count))
    if replicate:
        first=js(RUN/"eval-lock.json");locked.update(first["donors"]+first["full"])

    assert not locked.intersection(seeds+full)
    save(RUN/(prefix+"eval-lock.json"),dict(donors=seeds,full=full,per_stratum=cap,replication_B=js(MODELS/"best.json")["files"]["weights"]["sha256"] if replicate else None,rule="sort by SHA-256 of seed/floor/encounter; one world per stratum",select_model="lowest disjoint validation route NLL; break ties earlier"))
    groups=defaultdict(dict);statuses=Counter()
    with workers() as w:
        for i in range(0,len(seeds),32):
            jobs=[dict(fulljob(s),record_roots=True) for s in seeds[i:i+32]]
            for job,r in zip(jobs,run(w,jobs),strict=True):
                statuses[r["status"]]+=1
                assert not r["interventions"]
                for e in r.get("entries",[]):
                    if e["room"] not in ("Weak","Normal","Elite","Boss"):continue
                    key=(e["act"],"Normal" if e["room"]=="Weak" else e["room"],e["boss"])
                    score=stable("panel",job["seed"],e["floor"],e["enc"])
                    g=groups[key]
                    if job["seed"] in g and g[job["seed"]][0]<=score:continue
                    root=dict(e,seed=job["seed"],prefix=r["tape"][:e["pos"]],assist=False,id=score)
                    g[job["seed"]]=score,root
    roots=[r for k,g in sorted(groups.items()) for _,r in sorted(g.values())[:cap]]
    zipout(RUN/(prefix+"natural-panel.json.gz"),roots)
    save(RUN/(prefix+"donors.json"),dict(seconds=time.monotonic()-start,statuses=statuses,panel=len(roots),
                               strata={str(k):len(v) for k,v in groups.items()}))
    print(len(roots),flush=True)

if __name__=="__main__":panel("--replicate" in sys.argv)
