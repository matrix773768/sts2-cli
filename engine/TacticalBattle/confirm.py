"""Open the frozen, paired confirmation sets only after all four endpoints are locked."""
from evaluate import *
from collections import Counter
from roots import load
from finish_plan import COMPARISON
if __name__=="__main__":
    locks=read(OUT/"locked.json")
    assert set(locks)==set(ARMS)
    roots=load(OUT/"panel.json.gz")+load(OUT/"panel-rare.json.gz")
    ids=[r["id"] for r in roots]
    assert len(set(ids))==len(ids)
    for arm in ("REP5",*COMPARISON):
        path=None if arm=="REP5" else WORK/"qualified"/arm/"latest.pt"
        if path:assert file_hash(path)==locks[arm]["sha"]
        confirm(arm,path,roots)
        print(arm,len(ids),flush=True)
