"""Acquire natural prefixes and freeze a balanced one-root-per-world panel."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from time import perf_counter, time

import loop1_source
import pipeline
from shared_paths import HARD,PINS,pinned
from special_portfolio_data import get
from verify_portfolio_paths import BOSS, ELITE, ENCOUNTERS, FIRST, MAX_WORLDS, NIGHT, OUT, P2B, P4A, P5A, RAW, TARGET, WORKERS, cutoff, digest, pin, read, save


def isolation():
    parent=read(NIGHT/"training-source-contract-00.json")
    prev=read(P2B/"source-contract.json")
    ranges={tuple(x) for x in parent["exclude"]+prev["isolation"]["ranges"]}
    ranges.add(tuple(parent["capacity_range"]))
    ranges.add((prev["start"],prev["count"]))
    assert all(not (FIRST<a+n and a<FIRST+MAX_WORLDS) for a,n in ranges)
    files=(HARD/"panel.json",HARD/"natural-panel.json",P2B/"root-plan.json",NIGHT/"training-source-contract-00.json",
           P4A/"evaluation-plan.json",P5A/"frozen-predictions.json")
    used={r["job"]["seed"] for f in files[:2] for g in read(f)["panels"].values() for r in g}
    used.update(r["seed"] for r in read(files[2])["roots"])
    used.update(s for k in ("full","screen","extra") for s,_ in read(files[4])[k])
    used.update(r["seed"] for r in read(files[5])["panel"])
    assert not any(FIRST<=s<FIRST+MAX_WORLDS for s in used)
    return dict(ranges=sorted(ranges),explicit_opened_worlds=len(used),
                source_registry={f.name:sha256(f.read_bytes()).hexdigest() for f in files})


def enroll(rows):
    ordered={e:sorted(rows[e],key=lambda r:digest(["5b-world-order-v1",e,r["id"]])) for e in ENCOUNTERS}
    used=set()
    positions=Counter()
    panel=[]
    for rank in range(171):
        if rank==170:
            groups=(ELITE,BOSS)
            members=[e for subset in groups for e in sorted(subset,key=lambda e:digest(["5b-final-extra",e]))[:4]]
        else:
            members=list(ENCOUNTERS)
        members.sort(key=lambda e:(len(ordered[e]),digest(["5b-round",rank,e])))
        batch=[]
        for e in members:
            ix=positions[e]
            xs=ordered[e]
            while ix<len(xs) and xs[ix]["seed"] in used:
                ix+=1
            if ix==len(xs):
                return panel
            row=xs[ix]
            batch.append(dict(row,encounter_rank=rank+1,position=len(panel)+len(batch)))
            positions[e]=ix+1
            used.add(row["seed"])
        panel.extend(batch)
    assert len(panel)==TARGET
    return panel


def unpack(ref,rows,statuses):
    data=get(ref)
    for wi,(w,proof) in enumerate(zip(data["worlds"],data["proof"],strict=True)):
        s=w["world"]
        assert s==proof["world"] and proof["hash"]==w["hash"]
        statuses[w["status"]]+=1
        for fi,f in enumerate(w["settled"]):
            e=f["enc"]
            if e not in ENCOUNTERS:
                continue
            assert f["room"]==("Elite" if e in ELITE else "Boss")
            shift=f["entry_step"]
            assert proof["entries"][fi]==[shift,f["floor"],e,f["room"],f["boss"],f["entry"]]
            j=pipeline.p.full(s,task="C",prefix=w["tape"][:shift],floor=f["floor"],act=1,enc=e,room=f["room"],boss=f["boss"],pct=0,measure_prefix=True)
            identity=f"{s}:{digest(j['prefix'])}"
            rows[e].append(dict(id=identity,seed=s,room=f["room"],encounter=e,hp=f["entry"],before=f["before"],
                                deck=[w["cards"][i] for i in f["deck"]],job=j,fight_index=fi,world_index=wi,source=ref))


def run():
    t=perf_counter()
    if (OUT/"entrance-plan.json").exists():
        get(read(OUT/"entrance-plan.json")["roster"])
        return
    scope=dict(first=FIRST,max_worlds=MAX_WORLDS,first_checkpoint=4096,extra_wave=1024,target=TARGET,
               roster_rule="one per source, equal 12-encounter rounds; final four per room by fixed hash",
               minimum=1032,isolation=isolation(),
               policy={k:PINS[k] for k in ("greedy","combat","card_rewards","outside","outside_metadata")})
    for ref in scope["policy"].values():
        pinned(ref)
    save(OUT/"source-contract.json",scope)
    loop1_source.RAW=pipeline.RAW=pipeline.p.native.LOG=pipeline.p.wire.LOG=RAW
    from collections import defaultdict
    rows=defaultdict(list)
    statuses=Counter()
    rooms=Counter()
    refs=[]
    panel=[]
    with ThreadPoolExecutor(WORKERS) as pool:
        for i in range(0,MAX_WORLDS,128):
            if time()+120>=cutoff("source"):
                break
            for ref,r in pool.map(loop1_source.block,range(FIRST+i,FIRST+i+128,8)):
                refs.append(ref)
                rooms.update(r)
                unpack(ref,rows,statuses)
            count=len(refs)*8
            if count%512==0:
                save(OUT/"source-index.json",dict(files=refs,worlds=count,rooms=rooms,status=statuses,elapsed=perf_counter()-t))
                print("5B source",count,"worlds",dict(rooms),flush=True)
            if count>=4096 and count%1024==0:
                panel=enroll(rows)
                if len(panel)==TARGET:
                    break
    panel=enroll(rows)
    assert len(panel)==len({r["seed"] for r in panel}) and all(FIRST<=r["seed"]<FIRST+MAX_WORLDS for r in panel)
    dest=RAW/"entrances.json.gz"
    reserve=RAW/"natural-pool.json.gz"
    save(dest,panel)
    save(reserve,rows)
    save(OUT/"source-index.json",dict(files=refs,worlds=len(refs)*8,rooms=rooms,status=statuses,elapsed=perf_counter()-t))
    save(OUT/"entrance-plan.json",dict(roster=pin(dest),natural_pool=pin(reserve),count=len(panel),target=TARGET,
         coverage=Counter(r["encounter"] for r in panel),available={e:len(v) for e,v in rows.items()},
         id_order_sha=digest([r["id"] for r in panel]),worlds=len(refs)*8,elapsed=perf_counter()-t))
    print("5B locked",len(panel),"new roots",dict(Counter(r["encounter"] for r in panel)),flush=True)


if __name__=="__main__":
    run()
