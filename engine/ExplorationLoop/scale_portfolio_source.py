"""Produce fresh audited roots, then freeze the 120- and 96-root options."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from time import perf_counter, time

from scale_portfolio_paths import DRAWS, EXP, FIRST, OUT, PILOT, RAW, SOURCE_COUNT, checked, cutoff, digest, read, save
from shared_paths import HARD, PINS, pinned
import loop1_source
import pipeline


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def isolation():
    pilot=read(PILOT/"source-contract.json")
    previous=read(EXP/"m1-rep-12j-hard-learn/first/train-source-policy.json")
    ranges={tuple(k) for k in pilot["disjoint_ranges"]}
    ranges.update(((pilot["start"],pilot["count"]),(previous["start"],previous["cap"])))
    assert not any(FIRST<a+n and a<FIRST+SOURCE_COUNT for a,n in ranges)
    opened=set()
    references={}
    for file in ("panel.json","natural-panel.json"):
        path=HARD/file
        references[file]=fingerprint(path)
        opened.update(e["job"]["seed"] for group in read(path)["panels"].values() for e in group)
    assert not any(FIRST<=s<FIRST+SOURCE_COUNT for s in opened)
    return dict(ranges=sorted(ranges),opened_dev=len(opened),panel_sha=references,
                pilot_registry_sha=fingerprint(PILOT/"source-contract.json"),
                previous_training_registry_sha=fingerprint(EXP/"m1-rep-12j-hard-learn/first/train-source-policy.json"))


def acquire():
    scope=dict(start=FIRST,count=SOURCE_COUNT,shard=8,isolation=isolation(),
               policy={k:PINS[k] for k in ("greedy","combat","card_rewards","outside","outside_metadata")})
    for ref in scope["policy"].values():
        pinned(ref)
    save(OUT/"source-contract.json",scope)
    loop1_source.RAW=pipeline.RAW=pipeline.p.native.LOG=pipeline.p.wire.LOG=RAW
    refs=[]
    counts=Counter()
    start=perf_counter()
    with ThreadPoolExecutor(12) as pool:
        for base in range(FIRST,FIRST+SOURCE_COUNT,96):
            if time()+36>=cutoff("source"):
                break
            for ref,rooms in pool.map(loop1_source.block,range(base,min(base+96,FIRST+SOURCE_COUNT),8)):
                refs.append(ref)
                counts.update(rooms)
            save(OUT/"source-index.json",dict(files=refs,rooms=counts,worlds=len(refs)*8,elapsed=perf_counter()-start))
    for ref in refs:
        archive=read(checked(ref)[0])
        for index,(world,proof) in enumerate(zip(archive["worlds"],archive["proof"],strict=True)):
            assert world["world"]==proof["world"]
            yield world,ref,index


def freeze_roots(worlds):
    needed={e["job"]["enc"]:e["job"]["room"] for group in read(HARD/"panel.json")["panels"].values() for e in group}
    assert Counter(needed.values())=={"Elite":6,"Boss":6}
    roster={e:[] for e in needed}
    statuses=Counter()
    for w,ref,ix in worlds:
        seed=w["world"]
        statuses[w["status"]]+=1
        for fi,f in enumerate(w["settled"]):
            encounter=f["enc"]
            if encounter not in needed:
                continue
            assert f["room"]==needed[encounter]
            offset=f["entry_step"]
            job=pipeline.p.full(seed,task="C",prefix=w["tape"][:offset],floor=f["floor"],act=1,
                                enc=encounter,room=f["room"],boss=f["boss"],pct=0,measure_prefix=True)
            identity=f"{seed}:{digest(job['prefix'])}"
            roster[encounter].append(dict(id=identity,seed=seed,prefix_offset=offset,job=job,room=f["room"],
                  encounter=encounter,hp=f["entry"],before=f["before"],deck=[w["cards"][i] for i in f["deck"]],
                  source=ref,world_index=ix,fight_index=fi))
    for e,rows in roster.items():
        rows.sort(key=lambda r:digest(["p2b-entrance-v1",e,r["id"]]))
    used=set()
    key_set=set()
    selected=[]
    for rank in range(1,11):
        for e in sorted(needed,key=lambda e:digest(["p2b-order",rank,e])):
            row=next(r for r in roster[e] if r["seed"] not in used)
            row["encounter_rank"]=rank
            used.add(row["seed"])
            row["conditions"]={a:[int(digest(["p2b-condition-v1",row["id"],a,j])[:16],16)&((1<<63)-1)
                                    for j in range(DRAWS)] for a in ("A","B")}
            keys=row["conditions"]["A"]+row["conditions"]["B"]
            assert len(set(keys))==2*DRAWS and key_set.isdisjoint(keys)
            key_set.update(keys)
            selected.append(row)
    assert len(used)==len(selected)==120
    save(OUT/"root-options.json",dict(roots=selected,draws=DRAWS,candidates={e:len(x) for e,x in roster.items()},
         roster_sizes=[120,96],historical_source_status=statuses,ranking="public physical entrance hash; 10 rounds across all encounters"))
    print("frozen",len(selected),"roots",dict(statuses),flush=True)


if __name__=="__main__":
    freeze_roots(acquire())
