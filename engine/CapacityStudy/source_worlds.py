"""Native, independently replayed source worlds for two disjoint confirmation roles."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import hashlib
import threading
from time import perf_counter,time

import numpy as np

from capacity_study import ASSET,OUT,PILOT,RAW,REPO,cutoff,read,receipt,save,seal,sha,verify_asset
from native_eval import frozen_assets,key,p
from study_paths import HARD, RAW as TRAIN_RAW, OUT as HIST
import pipeline

SPECS={"condition":(4001700000,4096),"hard":(4001720000,4096),"natural":(4001740000,1024)}
ROOMS=("Elite","Boss")
WAVE=128


def rank(*values):
    return hashlib.sha256(repr(("CAPACITY1-independent-v1",*values)).encode()).digest()


def independent_domains():
    spans=list(SPECS.values())
    known=set()
    index=read(HIST/"cache-index.json")
    for pin in index["files"]:
        with np.load(TRAIN_RAW/pin["file"],allow_pickle=False) as shard:
            known.update(np.unique(shard["meta"][:,2]).tolist())
    for f in (HARD/"panel.json",HARD/"natural-panel.json"):
        for entries in read(f)["panels"].values():
            known.update(e["job"]["seed"] for e in entries)
    search=REPO/"experiments/m1-rep-13-search-0/roots.json"
    roots=read(search)
    known.update(r["job"]["seed"] for role in ("pilot","remainder") for r in roots[role])
    # Examined public metadata from the already opened development plan, if available.
    dev=RAW/"prediction/facts.json.gz"
    if dev.exists():
        known.update(r["seed"] for group in read(dev).values() for r in group)
    for start,cap in spans:
        assert not any(start<=world<start+cap for world in known)
        assert all(x==start or x+n<=start or start+cap<=x for x,n in spans)
    policy=dict(spans={k:list(v) for k,v in SPECS.items()},exclude_cached_and_existing_development=len(known),
                historical_native=sha(HARD/"panel.json"),historical_natural=sha(HARD/"natural-panel.json"),
                search_roots_sha256=sha(search),historical_cache_index=sha(HIST/"cache-index.json"),
                source="Frozen U5313 greedy, B-XL@32000 and REP-5; independently replay all world tapes",
                condition_order="fixed wave then SHA rank; unique world assignment; candidate screen based only on public menus",
                hard_order="first complete seed wave containing both quotas; fixed domain hash within rooms",
                natural_order="first complete seed wave containing 512 naturally encountered fights, fixed domain hash",
                quotas=dict(condition={"Elite":256,"Boss":256},hard={"Elite":512,"Boss":512},natural={"all":512}))
    # Development facts may finish after initial source production. Fixed policy
    # contains only stable historical references, with later overlap checks separate.
    locked=OUT/"source-freeze.json"
    if locked.exists():
        expected=read(locked)
        assert all(expected[k]==v for k,v in policy.items() if k!="exclude_cached_and_existing_development")
    else:
        seal(locked,policy)
    return known


def make_entry(world, fight, pin):
    offset=fight["entry_step"]
    job=p.full(world["world"],task="C",prefix=world["tape"][:offset],floor=fight["floor"],act=1,
               enc=fight["enc"],room=fight["room"],boss=fight["boss"],pct=0,measure_prefix=True)
    return dict(job=job,entry=fight["entry"],before=fight["before"],
                deck=[world["cards"][i] for i in fight["deck"]],source=pin["path"])


def wave(role, ordinal, lanes, exe):
    first,cap=SPECS[role]
    first+=ordinal*WAVE
    assert (ordinal+1)*WAVE<=cap
    dest=OUT/"sources"/role/f"wave-{ordinal:03}.json.gz"
    if dest.exists():
        previous=read(dest)
        assert previous["role"]==role and previous["first"]==first
        for pin in previous["sources"]:
            verify_asset(pin)
        return previous
    state=threading.local()
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    def shard(start):
        path=RAW/"sources"/role/f"{start}.json.gz"
        seeds=list(range(start,start+8))
        if not path.exists():
            if not hasattr(state,"outer"):
                state.outer=p.native.scorer()
            worlds=p.sim([p.full(x,infer=True,extended=True) for x in seeds],exe,state.outer)
            compact=[p.native.compact(w) for w in worlds]
            proof=p.tape_audit.verify(compact,p.AUDIT)
            assert len(compact)==len(proof)==len(seeds)
            save(path,dict(worlds=compact,proof=proof))
        pack=read(path)
        assert [w["world"] for w in pack["worlds"]]==seeds==[r["world"] for r in pack["proof"]]
        pin=receipt(path)
        return pin,[make_entry(w,f,pin) for w in pack["worlds"] for f in w["settled"] if role=="natural" or f["room"] in ROOMS],Counter(w["status"] for w in pack["worlds"])
    start=perf_counter()
    sources,entries,status=[],[],Counter()
    with ThreadPoolExecutor(lanes) as pool:
        for pin,batch,observed in pool.map(shard,range(first,first+WAVE,8)):
            sources.append(pin)
            entries.extend(batch)
            status.update(observed)
    result=dict(role=role,ordinal=ordinal,first=first,worlds=WAVE,sources=sources,entries=entries,
                status=dict(status),rooms=dict(Counter(e["job"]["room"] for e in entries)),wall_s=perf_counter()-start)
    save(dest,result)
    print("Source",role,ordinal,dict(result["rooms"]),round(result["wall_s"],1),flush=True)
    return result


def condition_sources(waves, lanes):
    independent_domains()
    exe=verify_asset(frozen_assets()["independent"])
    for i in range(waves):
        if time()+120>=cutoff("eval_stop"):
            return
        wave("condition",i,lanes,exe)


def confirmation_sources(lanes):
    selection=OUT/"selection.json"
    if not selection.is_file() or not (OUT/"development-end.json").is_file():
        raise RuntimeError("Development-selected weights and complete Historical audit must be frozen")
    known=independent_domains()
    exe=verify_asset(frozen_assets()["independent"])
    for role in ("hard","natural"):
        all_entries,refs=[],[]
        for i in range(SPECS[role][1]//WAVE):
            if time()+180>=cutoff("eval_stop"):
                return
            data=wave(role,i,lanes,exe)
            all_entries.extend(data["entries"])
            refs.extend(data["sources"])
            counts=Counter(e["job"]["room"] for e in all_entries)
            if (role=="natural" and len(all_entries)>=512) or (role=="hard" and all(counts[r]>=512 for r in ROOMS)):
                break
        assert not known.intersection(e["job"]["seed"] for e in all_entries)
        assert (role=="natural" and len(all_entries)>=512) or (role=="hard" and all(counts[r]>=512 for r in ROOMS))
        if role=="hard":
            rooms={r:sorted([e for e in all_entries if e["job"]["room"]==r],
                            key=lambda e:rank(role,r,key(e)))[:512] for r in ROOMS}
            entries=[e for pair in zip(*rooms.values(),strict=True) for e in pair]
        else:
            entries=sorted(all_entries,key=lambda e:rank(role,key(e)))[:512]
        assert len({key(e) for e in entries})==len(entries)
        seal(OUT/f"confirm-{role}-panel.json",dict(selection=sha(selection),source_policy=sha(OUT/"source-freeze.json"),
                            entries=entries,sources=refs,pool_counts=dict(counts)))


if __name__=="__main__":
    cmd=ArgumentParser()
    cmd.add_argument("role",choices=("condition","confirmation"))
    cmd.add_argument("--waves",type=int,default=8)
    cmd.add_argument("--lanes",type=int,default=4)
    args=cmd.parse_args()
    if args.role=="condition":
        condition_sources(args.waves,args.lanes)
    else:
        confirmation_sources(args.lanes)
