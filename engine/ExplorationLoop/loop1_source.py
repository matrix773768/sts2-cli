"""Acquire isolated natural entrance worlds with the frozen outside policy."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from threading import local
from time import perf_counter,time

from loop1_paths import ASSET,FRESH_FIRST,FRESH_SIZE,OUT,RAW,REPO,cutoff,open_pin,pin,read,save,sha
from shared_paths import HARD,PINS,pinned
from pipeline import p

LOCAL=local()


def block(first):
    folder=RAW/"source"
    dest=folder/f"{first}.json.gz"
    seeds=list(range(first,first+8))
    if not dest.exists():
        if not hasattr(LOCAL,"outside"):LOCAL.outside=p.native.scorer()
        worlds=p.sim([p.full(s,infer=True,extended=True) for s in seeds],pinned(PINS["greedy"]),LOCAL.outside)
        compact=[p.native.compact(w) for w in worlds]
        proof=p.tape_audit.verify(compact,p.AUDIT)
        assert [z["world"] for z in proof]==seeds
        save(dest,dict(worlds=compact,proof=proof))
    data=read(dest)
    assert [z["world"] for z in data["worlds"]]==seeds==[z["world"] for z in data["proof"]]
    return pin(dest),Counter(f["room"] for w in data["worlds"] for f in w["settled"])


def run():
    import pipeline
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    end=FRESH_FIRST+FRESH_SIZE
    old=read(REPO/"experiments/m1-rep-12h-night/protocol.json")["splits"].values()
    archived=read(REPO/"experiments/m1-rep-12j-hard-learn/first/train-source-policy.json")
    old=[*old,(archived["start"],archived["cap"]),(4294900000,4096),(4294910000,64)]
    assert not any(FRESH_FIRST<a+n and a<end for a,n in old)
    opened={e["job"]["seed"] for name in ("panel.json","natural-panel.json")
            for entries in read(HARD/name)["panels"].values() for e in entries}
    assert not any(FRESH_FIRST<=s<end for s in opened)
    for k in ("greedy","combat","card_rewards","outside","outside_metadata"):pinned(PINS[k])
    spec=dict(first=FRESH_FIRST,total=FRESH_SIZE,batch=8,source={k:PINS[k] for k in
                  ("greedy","combat","card_rewards","outside","outside_metadata")})
    markers=[]
    count=Counter()
    started=perf_counter()
    save(OUT/"fresh-source-contract.json",spec)
    with ThreadPoolExecutor(12) as pool:
        for first in range(FRESH_FIRST,end,128):
            if time()+120>=cutoff("production"):break
            for ref,rooms in pool.map(block,range(first,first+128,8)):
                markers.append(ref)
                count.update(rooms)
            save(OUT/"fresh-source.json",dict(spec=spec,sources=markers,counts=count,worlds=len(markers)*8,
                                             wall=perf_counter()-started))
            print("new source worlds",len(markers)*8,dict(count),flush=True)


if __name__=="__main__":
    run()
