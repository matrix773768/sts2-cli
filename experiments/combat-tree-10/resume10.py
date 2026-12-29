"""Receipt for the input adapter correction. No policy or allocation changes."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from types import SimpleNamespace
import panels10 as task
from panels10 import *
LOCK='56055f7644a8a32886d0d5b9e8bbd4e02275de570f98e051787f29df85cb1dfd'
PLAN='bdce6b50bb4ceb573fe3392598ce12535a28457112d1235466e4c86137a32178'
def source(item,probe,bun):
    # intake and load take an object with a .probe method. The original shard
    # passed that method itself, causing AttributeError before policy invocation.
    return load(item,SimpleNamespace(probe=probe),bun)
def execute(group,arm,i,m):
    assert digest(__file__)==get('intake-repair.json')['adapter']
    task.load=source
    return shard(group,arm,i,m)
def main(t,pn):
    assert digest(OUT/'freeze.json')==LOCK and digest(OUT/'assignment.json')==PLAN
    repair='intake-repair.json'
    if not (OUT/repair).exists():
        before={k.relative_to(OUT).as_posix():digest(k)for d in ('issued','result')for k in (OUT/d).rglob('*') if k.is_file()}
        info('input correction',len(before),save(repair,dict(at=now(),adapter=digest(__file__),freeze=LOCK,
          allocation=PLAN,before=before,exception="AttributeError: 'Probe' object has no attribute 'probe' at intake before play on non-EB entries")))
    assert 1<=t+pn<=8
    with ProcessPoolExecutor(max_workers=t+pn,mp_context=get_context('spawn'))as pool:
        jobs=[pool.submit(execute,group,arm,i,m)for group,arm,m in [('both','T',t),('fresh','P',pn)] for i in range(m)]
        info('assigned',sum(x.result()for x in jobs))
if __name__=='__main__':main(*map(int,sys.argv[1:]))
