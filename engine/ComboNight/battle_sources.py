"""Reconcile the registered single-battle world panel with the worlds providing settled entrances."""
from identity import *
from collections import Counter

def audit():
    seal=read(OUT/"final-seal.json");split=seal["battle_split"]
    expected,n=read(OUT/"protocol.json")["splits"][split]
    counts=Counter();missing=[];observed=set();fights=0
    for p in sorted((DATA/"greedy"/split).glob("*.gz")):
        for w in read(p):
            seed=w["world"];assert seed not in observed;observed.add(seed)
            counts[w["status"]]+=1;fights+=len(w["settled"])
            if not w["settled"]:missing.append(dict(world=seed,status=w["status"],tape_length=len(w["tape"])))
    assert observed==set(range(expected,expected+n))
    metrics=read(OUT/"final-battle-metrics.json")["pairs"][seal["challenger"]+"-B"]["all"]["hp"]
    assert (metrics["worlds"],metrics["n"])==(n-len(missing),fights)
    write(OUT/"final-battle-worlds.json",dict(registered=n,contributing=n-len(missing),fights=fights,
          baseline_statuses=counts,without_settled_entrances=missing,final_seal=sha(OUT/"final-seal.json")))

if __name__=="__main__":audit()
