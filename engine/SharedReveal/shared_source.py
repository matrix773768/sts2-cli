"""Select proven historical training entrances and independently verify new development entrances."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import threading
from time import perf_counter

from shared_paths import ASSET, HARD, DEVELOP, LEARN, OUT, PINS, RAW, REPO, ROOMS, open_pin, pin, pinned, read, save, sha
from search_census import rank
import pipeline
from pipeline import p


def configure():
    RAW.mkdir(parents=True, exist_ok=True)
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    p.torch.set_num_threads(1)


@lru_cache(maxsize=32)
def material(path, digest):
    return read(open_pin(dict(path=path,sha256=digest)))


def materialize(ref, row):
    source=material(ref["path"],ref["sha256"])
    w=source["worlds"][row["world_index"]]
    assert source["proof"][row["world_index"]]["world"]==w["world"]==row["seed"]
    f=w["settled"][row["fight_index"]]
    assert f["room"]==row["room"] and f["entry_step"]==row["offset"]
    q=p.full(w["world"],task="C",prefix=w["tape"][:f["entry_step"]],floor=f["floor"],act=1,
             enc=f["enc"],room=f["room"],boss=f["boss"],pct=0,measure_prefix=True)
    return dict(job=q,entry=f["entry"],before=f["before"],deck=[w["cards"][i] for i in f["deck"]],source=ref)


def train():
    policy=LEARN/"train-panel.json.gz"
    panel=read(policy)
    assert read(LEARN/"train-O96.json")["identity"]["panel"]==sha(policy)
    out={}
    for room in ROOMS:
        possible=sorted(panel["panels"][room],key=lambda z:rank("shared-train-entrance",z["seed"],z["offset"]))
        out[room]=[dict(x,room=room,ref=panel["sources"][x["source"]]) for x in possible[:1350]]
    return dict(rooms=out,policy=sha(policy))


def run():
    configure()
    t=perf_counter()
    training=train()
    data=OUT/"train-entrances.json"
    save(data,training)
    prior=[*read(REPO/"experiments/m1-rep-12h-night/protocol.json")["splits"].values(),
           *read(LEARN/"protocol.json")["independent_sources"].values(),
           (4294900000,4096),(4294910000,64),(4277000000,100000),(4277200000,8192)]
    start,n=DEVELOP
    assert all(start+n<=a or a+k<=start for a,k in prior)
    used={z["seed"] for g in training["rooms"].values() for z in g}
    for name in ("panel.json","natural-panel.json"):
        used.update(z["job"]["seed"] for rows in read(HARD/name)["panels"].values() for z in rows)
    assert not (set(range(start,start+n))&used)
    save(OUT/"development-source-policy.json",dict(range=DEVELOP,teacher=PINS["greedy"],
        contract="first 512 world seeds, expand by 128 only if either hard room has fewer than 190 independently verified entrances",
        prior_ranges=prior,training_entrances=sha(data)))
    local=threading.local()
    exe=pinned(PINS["greedy"])
    def block(seed):
        folder=RAW/"sources"
        file=folder/f"{seed}.json.gz"
        if not hasattr(local,"outside"): local.outside=p.native.scorer()
        if not file.exists():
            queries=[p.full(i,infer=True,extended=True) for i in range(seed,seed+8)]
            results=p.sim(queries,exe,local.outside)
            worlds=[p.native.compact(w) for w in results]
            proof=p.tape_audit.verify(worlds,p.AUDIT)
            assert len(worlds)==len(proof)==8
            save(file,dict(worlds=worlds,proof=proof))
        raw=read(file)
        ref=pin(file)
        rows=[]
        for wi,w in enumerate(raw["worlds"]):
            assert w["world"]==raw["proof"][wi]["world"]==seed+wi
            for fi,f in enumerate(w["settled"]):
                if f["room"] in ROOMS:
                    rows.append(dict(seed=w["world"],offset=f["entry_step"],room=f["room"],ref=ref,
                                     world_index=wi,fight_index=fi))
        return ref,rows
    refs,rooms=[],{k:[] for k in ROOMS}
    with ThreadPoolExecutor(12) as pool:
        for first in range(start,start+n,128):
            for ref,rows in pool.map(block,range(first,first+128,8)):
                refs.append(ref)
                for row in rows: rooms[row["room"]].append(row)
            print("new development sources",len(refs)*8,{k:len(v) for k,v in rooms.items()},flush=True)
            if first+128-start>=512 and min(map(len,rooms.values()))>=190:
                break
    for k,rows in rooms.items():
        rows.sort(key=lambda z:rank("shared-dev-entrance",z["seed"],z["offset"]))
    save(OUT/"dev-entrances.json",dict(rooms=rooms,files=refs,wall=perf_counter()-t,worlds=len(refs)*8))


if __name__=="__main__":
    run()
