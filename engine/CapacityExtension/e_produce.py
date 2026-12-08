"""Extend independent Hard coverage with the frozen TEMP-2A native collector."""
from argparse import ArgumentParser
from collections import Counter
import hashlib
from importlib.util import module_from_spec,spec_from_file_location
import sys
from time import perf_counter,time

import numpy as np

from e_paths import ASSET,CONFIRM,FIRST,FRESH,HERE,MODE,NIGHT,OUT,PRIMARY,RAW,REPO,TEMP2A,cutoff,primary_archived,read,receipt,save,seal,sha,verify_asset

# The original production modules use script-local imports. Bind their isolated
# paths before loading them, including when the pool spawns on Windows.
production_dir=HERE.with_name("TemporalProduction")
sys.path.insert(0,str(production_dir))
import prod_paths
prod_paths.RAW,prod_paths.OUT,prod_paths.FRESH,prod_paths.cutoff=RAW,OUT,FRESH,cutoff
prod_paths.split=lambda seed:"train"

# ActOne also imports a module called produce inside the native pipeline.
# A separate name keeps both modules importable in spawned workers.
production_spec=spec_from_file_location("capacity1e_temporal_produce",production_dir/"produce.py")
production=module_from_spec(production_spec)
sys.modules[production_spec.name]=production
production_spec.loader.exec_module(production)
from source_pool import SourceSupply,WAVE
from study_paths import HARD,OUT as TEMP,RAW as TRAIN_RAW,OLD


def source_policy():
    old_worlds=set()
    main=read(TEMP/"cache-index.json")
    assert read(TEMP/"cache-contract.json")["policy"]=="U5313+old C+O96"
    for pin in main["files"]:
        with np.load(TRAIN_RAW/pin["file"],allow_pickle=False) as f:
            old_worlds.update(np.unique(f["meta"][:,2]).tolist())
    for name in ("panel.json","natural-panel.json"):
        for part in read(HARD/name)["panels"].values():
            old_worlds.update(x["job"]["seed"] for x in part)
    dev=PRIMARY/"prediction-freeze.json"
    frozen=read(dev)
    old_worlds.update(x["seed"] for part in read(verify_asset(frozen["facts"])).values() for x in part)
    n4=read(NIGHT/"ordinary/index.json")
    old_worlds.update(seed for src in n4["files"] for seed,_ in src["positions"])
    for name in ("hard","natural"):
        for e in read(PRIMARY/f"confirm-{name}-panel.json")["entries"]:
            old_worlds.add(e["job"]["seed"])
    cp1_cond=read(verify_asset(read(PRIMARY/"condition-plan.json")["raw"]))
    old_worlds.update(e["world"] for e in cp1_cond["rows"])
    for low,size in (FRESH,*CONFIRM.values()):
        assert all(not low<=world<low+size for world in old_worlds)
        assert all(s==low or s+n<=low or low+size<=s for s,n in (FRESH,*CONFIRM.values()))
    domains=read(PRIMARY/"source-freeze.json")["spans"]
    if MODE!="factorial":
        prior=read(FIRST/"sources-freeze.json")
        domains.update({"E source":prior["fresh"],**prior["independent"],"E route":[3986240000,8192]})
        if MODE=="reserve" and (FIRST.parent/"large/sources-freeze.json").exists():
            prior=read(FIRST.parent/"large/sources-freeze.json")
            domains.update({"E-LARGE source":prior["fresh"],**{f"L-{k}":v for k,v in prior["independent"].items()}})
    assert all(end+cap<=start or start+n<=end for start,n in (FRESH,*CONFIRM.values()) for end,cap in domains.values())
    # Both CEILING panels use separate v0.114.0 environments and assigned seed
    # bands, whose frozen identities remain outside the experiment.
    ceilings={str(path.relative_to(REPO)):sha(path) for path in REPO.glob("experiments/m1-rep-16-ceiling-*/archive.json")}
    build=read(TEMP2A/"build.json")["binary"]
    verify_asset(build)
    pins=read(REPO/"experiments/m1-rep-12h-night/protocol.json")["assets"]
    assert pins["value"]["sha256"]==OLD
    for k in ("combat","greedy","card_rewards","outside","outside_metadata","value"):
        verify_asset(pins[k])
    freeze=dict(policy="U5313+historical old C+O96",game="v0.113.0 A10 Ironclad",
                fresh=list(FRESH),independent={k:list(v) for k,v in CONFIRM.items()},excluded_worlds=len(old_worlds),
                primary=primary_archived(),old_cache=sha(TEMP/"cache-index.json"),ceiling_archives=ceilings,
                native=build,pins={k:pins[k] for k in ("combat","greedy","card_rewards","outside","outside_metadata","value")},
                source_rule="complete 256-world waves; at most one naturally reached entrance per room per source world",
                root_rule="unchanged TEMP-2A chronological full legal four-C selection and native physical copy",
                split="entire newly drawn ancestry training only; reserved independent seeds are disjoint")
    token=seal(OUT/"sources-freeze.json",freeze)
    return token,verify_asset(build)


def order_key(x):
    return hashlib.sha256(f'CAPACITY1E/entry/{x["seed"]}/{x["room"]}/{x["offset"]}'.encode()).digest()


def chosen_entries(rows,counters,quota):
    selected={}
    for entry in rows:
        room=entry["room"]
        if quota and counters[room]>=quota:
            continue
        key=(entry["seed"],room)
        prior=selected.get(key)
        if not prior or order_key(entry)<order_key(prior):
            selected[key]=entry
    return sorted(selected.values(),key=lambda r:(r["seed"],r["room"],r["offset"]))


def large_forecast(rates, counts, doses):
    first=read(FIRST/"hard-progress.json")["waves"]
    rooms=prod_paths.ROOMS
    mixed=[w for w in first if all(w["group_counts"].get(r,0) for r in rooms)]
    mixed_s=sum(w["wall_s"] for w in mixed)
    concurrent={r:sum(w["group_counts"][r] for w in mixed)/mixed_s for r in rooms}
    # The faster room drops out at quota, leaving more lanes for the other.
    # Estimate both regimes from the completed factorial production and
    # discount them if the new run's pilot is slower.
    solo={}
    for r in rooms:
        waves=[w for w in first if list(w["group_counts"])==[r]]
        solo[r]=(sum(w["group_counts"][r] for w in waves)/sum(w["wall_s"] for w in waves)
                 if waves else concurrent[r])
    discount=min(1.,*(rates[r]/concurrent[r] for r in rooms))
    forecast={}
    for n in doses:
        need={r:max(0,n-counts[r]) for r in rooms}
        shared=min(need[r]/concurrent[r] for r in rooms)
        finish=max(max(0.,need[r]-shared*concurrent[r])/solo[r] for r in rooms)
        forecast[n]=1.08*(shared+finish)/discount
    return forecast,dict(mixed_per_s=concurrent,solo_per_s=solo,pilot_discount=discount,
                         completed_reference=sha(FIRST/"hard-progress.json"))


def target_from_pilot(progress):
    first=progress["waves"][0]
    rates={r:first["group_counts"][r]/max(first["wall_s"],1) for r in prod_paths.ROOMS}
    assert min(rates.values())>0
    available=cutoff()-time()
    doses=(16384,32768,49152,57344,65536) if MODE=="large" else (16384,32768)
    if MODE=="large":
        forecast,scale=large_forecast(rates,progress["group_counts"],doses)
    else:
        forecast={n:max((n-progress["group_counts"][r])/rates[r] for r in rates)*1.12 for n in doses}
        scale=None
    target=max((n for n in doses if forecast[n]+120<=available),default=16384)
    if MODE=="reserve":
        target=1_000_000
    record=dict(per_room=target,total=2*target,pilot=first["ordinal"],rooms_per_s=rates,
                available_s=available,target_forecast_s={str(i*2):seconds for i,seconds in forecast.items()},
                basis="pilot measured source, native replay, branch materialization and writes; fixed before production wave 2")
    if scale is not None:
        record["same_policy_reference"]=scale
    seal(OUT/"production-allocation.json",record)
    return target


def finalize(index,quota):
    count=dict.fromkeys(prod_paths.ROOMS,0)
    admitted,n_all={},Counter()
    worlds,decks=set(),set()
    encounters,relics,rounds,mechanisms=Counter(),Counter(),Counter(),Counter()
    available=min(counts for counts in index["group_counts"].values())
    balanced=min(quota,available)
    for wave in index["waves"]:
        for ref in wave["shards"]:
            obj=read(verify_asset(ref))
            assert obj["identity"]==index["identity"]
            take=[]
            for i,g in enumerate(obj["groups"]):
                room=g["room"]
                if count[room]>=balanced:
                    continue
                take.append(i)
                count[room]+=1
                worlds.add(g["seed"])
            if take:
                n=read(verify_asset(obj["proofs"]["natural"]))["rows"]
                g=read(verify_asset(obj["proofs"]["pairs"]))["rows"]
                naturals={r["id"]:r for r in n if "id" in r}
                counted=set()
                for i in take:
                    group=g[i]
                    encounters[group["enc"]]+=1
                    if group["natural"] not in counted:
                        entry=naturals[group["natural"]]
                        decks.add(hashlib.sha256(repr(entry["deck"]).encode()).hexdigest())
                        counted.add(group["natural"])
                    board=group["choices"][0]["C"]
                    rounds[f"{group['room']}/{board['round']}"]+=1
                    relics.update(name for name,_ in board["relics"])
                    mechanisms.update(c["category"] for c in group["choices"])
            for k,v in obj["stats"].items():
                n_all[k]+=v
            # Keep verified natural/later data in addition to the admitted G groups.
            admitted[ref["path"]]=dict(ref,admit=take,origin=obj["origin"])
    result=dict(identity=index["identity"],quota_per_room=quota,admitted=count,balanced=balanced,
                complete=balanced==quota,worlds_with_G=len(worlds),raw_counts=dict(n_all),witnessed_wave_count=len(index["waves"]),
                cold_wall_s=sum(r["wall_s"] for r in index["waves"]),shards=list(admitted.values()),
                coverage=dict(distinct_deck_signatures=len(decks),encounters=dict(encounters),C_rounds=dict(rounds),
                              relic_frequency=dict(relics),selection_categories=dict(mechanisms)),
                source_policy=sha(OUT/"sources-freeze.json"))
    if not balanced:
        raise RuntimeError("No verified balanced G data")
    save(OUT/"new-hard-index.json",result)
    print("Old-policy additional corpus",count,"new source worlds",len(worlds),flush=True)


def run(processes,lanes,source_workers):
    if (OUT/"new-hard-index.json").exists():
        return
    identity,exe=source_policy()
    stamp=OUT/"hard-progress.json"
    state=read(stamp) if stamp.exists() else dict(identity=identity,waves=[],group_counts={r:0 for r in prod_paths.ROOMS})
    assert state["identity"]==identity
    selection=OUT/"production-allocation.json"
    quota=read(selection)["per_room"] if selection.exists() else (target_from_pilot(state) if state["waves"] else 0)
    source=SourceSupply(source_workers)
    pool=production.ProductionPool(exe,identity,processes,lanes)
    ok=False
    try:
        for i in range(len(state["waves"]),FRESH[1]//WAVE):
            if quota and min(state["group_counts"].values())>=quota:
                break
            prior=state["waves"][-1]["wall_s"] if state["waves"] else 100.
            if time()+max(100.,prior*1.4+40)>cutoff():
                break
            started=perf_counter()
            source_result=source.wave(FRESH[0]+i*WAVE)
            if source_result is None:
                break
            roots,ref=source_result
            batch=chosen_entries(roots,state["group_counts"],quota)
            pieces=[(i*1000+j,rows) for j,rows in production.blocks(batch)]
            paths,elapsed,_=pool.wave("new-hard",pieces,"CAPACITY-1E/new")
            total=Counter()
            for file in paths:
                r=read(file)
                assert r["stats"]["branch"]==3*r["stats"]["complete"]
                total.update(g["room"] for g in r["groups"])
            for room,n in total.items():
                state["group_counts"][room]+=n
            info=dict(ordinal=i,wall_s=perf_counter()-started,native_s=elapsed,group_counts=dict(total),
                      sources=ref["sources"],source_worlds=ref["worlds"],source_counts=ref["counts"],
                      shards=[receipt(x) for x in paths],allocated=len(batch))
            state["waves"].append(info)
            save(stamp,state)
            print("CAPACITY-1E wave",i,"groups",state["group_counts"],"seconds",round(info["wall_s"],1),flush=True)
            if not quota:
                quota=target_from_pilot(state)
        ok=True
    finally:
        pool.close(graceful=ok)
    if quota and state["waves"]:
        finalize(state,quota)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--processes",type=int,default=8)
    cli.add_argument("--lanes",type=int,default=2)
    cli.add_argument("--source-workers",type=int,default=12)
    args=cli.parse_args()
    run(args.processes,args.lanes,args.source_workers)
