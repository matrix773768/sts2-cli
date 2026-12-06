"""Recover fresh independent Act 1 entrances under the frozen outside policy."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter,time

from pilot_portfolio_paths import EXP,FIRST,OUT,RAW,SOURCE_COUNT,cutoff,read,save
from portfolio_paths import checked,digest
import loop1_source
from shared_paths import HARD,PINS,pinned


def acquire():
    scope=dict(start=FIRST,count=SOURCE_COUNT,shard=8,policy={k:PINS[k] for k in
          ("greedy","combat","card_rewards","outside","outside_metadata")})
    for p in scope["policy"].values():
        pinned(p)
    old=list(read(EXP/"m1-rep-12h-night/protocol.json")["splits"].values())
    old.extend([(4254700000,2048),(4254800000,32768),(4294900000,4096),(4294910000,64),
                (4294920000,16000),(4294940000,2048),(4294944096,64)])
    assert all(not (FIRST < s+n and s < FIRST+SOURCE_COUNT) for s,n in old)
    opened={e["job"]["seed"] for file in ("panel.json","natural-panel.json")
            for group in read(HARD/file)["panels"].values() for e in group}
    assert all(not FIRST<=s<FIRST+SOURCE_COUNT for s in opened)
    scope.update(disjoint_ranges=old,opened_dev_worlds=len(opened))
    save(OUT/"source-contract.json",scope)
    import pipeline
    loop1_source.RAW=pipeline.RAW=pipeline.p.native.LOG=pipeline.p.wire.LOG=RAW
    start=perf_counter()
    refs=[]
    counts=Counter()
    with ThreadPoolExecutor(10) as pool:
        for base in range(FIRST,FIRST+SOURCE_COUNT,64):
            if time()+36>=cutoff("source"):
                break
            for ref,rooms in pool.map(loop1_source.block,range(base,base+64,8)):
                refs.append(ref)
                counts.update(rooms)
            save(OUT/"source-index.json",dict(files=refs,rooms=counts,scope=scope,
                                             elapsed=perf_counter()-start))
    worlds=[]
    for pin in refs:
        path,_=checked(pin)
        archive=read(path)
        for i,(world,proof) in enumerate(zip(archive["worlds"],archive["proof"],strict=True)):
            assert world["world"]==proof["world"] and world["world"] not in opened
            worlds.append((world,pin,i))
    print("verified sources",len(worlds),dict(counts),flush=True)
    return worlds


def freeze_roots(worlds):
    import pipeline
    from shared_paths import HARD
    from pilot_portfolio_paths import DRAWS
    roster={}
    needed={e["job"]["enc"]:e["job"]["room"] for rows in read(HARD/"panel.json")["panels"].values() for e in rows}
    assert len(needed)==12
    for world,pin,ix in worlds:
        seed=world["world"]
        for fi,f in enumerate(world["settled"]):
            offset=f["entry_step"]
            room=f["room"]
            if room in ("Weak","Normal"):
                group="Ordinary"
            elif f["enc"] in needed:
                group=f["enc"]
            else:
                continue
            job=pipeline.p.full(seed,task="C",prefix=world["tape"][:offset],floor=f["floor"],act=1,
                                enc=f["enc"],room=room,boss=f["boss"],pct=0,measure_prefix=True)
            pid=f"{seed}:{digest(job['prefix'])}"
            entry=dict(id=pid,seed=seed,prefix_offset=offset,job=job,room=group if group=="Ordinary" else room,
                       encounter=f["enc"],hp=f["entry"],before=f["before"],deck=[world["cards"][i] for i in f["deck"]],
                       source=pin,world_index=ix,fight_index=fi)
            roster.setdefault(group,[]).append(entry)
    used=set()
    result=[]
    for group,count in [*((k,2) for k in sorted(needed)),("Ordinary",3)]:
        eligible=sorted(roster[group],key=lambda r:digest(["p2a-entrance-v1",group,r["id"]]))
        chosen=[]
        for row in eligible:
            if row["seed"] in used:
                continue
            used.add(row["seed"])
            row["conditions"]={a:[int(digest(["p2a-condition-v1",row["id"],a,i])[:16],16)&((1<<63)-1)
                                         for i in range(DRAWS)] for a in ("A","B")}
            assert len(set(row["conditions"]["A"]+row["conditions"]["B"]))==2*DRAWS
            chosen.append(row)
            if len(chosen)==count:
                break
        assert len(chosen)==count,(group,len(chosen))
        result.extend(chosen)
    assert len(used)==len(result)==27
    save(OUT/"root-plan.json",dict(roots=result,draws=DRAWS,design="2 roots per natural Hard encounter, 3 independent ordinary probes, hashes only",
                                    counts=Counter(r["room"] for r in result),source_status=Counter(w["status"] for w,_,_ in worlds)))
    print("frozen roots",len(result),flush=True)


if __name__=="__main__":
    freeze_roots(acquire())
