"""Verify raw shard identity and retain compact action evidence for analysis."""
from collections import Counter,defaultdict
from gzip import decompress
from hashlib import sha256
import sys
from time import perf_counter

import numpy as np
import orjson
from pipeline import digest as native_digest
from pilot_portfolio_run import native_proof_matches
from scale_portfolio_paths import ASSET, DRAWS, NAMES, OUT, RAW, pin, read, save


def physical_evidence(fight):
    tape=tuple(sys.intern(row[2]) for row in fight["actions"])
    boundaries=tuple(t for t,_ in fight["cs"])
    max_no_hp=max_identical=0
    no_hp=identical=0
    previous=None
    old_hp=None
    for _,s in fight["cs"]:
        enemies=tuple((q.get("hp"),q.get("alive")) if isinstance(q,dict) else q for q in s["enemies"])
        vitals=(s["hp"],enemies)
        if vitals==old_hp:
            no_hp+=1
            same=all(s.get(k)==previous.get(k) for k in s.keys()-{"round","turn"})
            identical=identical+1 if same else 0
        else:
            no_hp=identical=0
        max_no_hp=max(max_no_hp,no_hp)
        max_identical=max(max_identical,identical)
        old_hp=vitals
        previous=s
    return tape,boundaries,max_no_hp,max_identical


def phase_actions(tape,boundaries):
    # First two turns, complete middle turns, and the actual final turn.
    end=boundaries[-1]+1 if boundaries else 0
    early=min(boundaries[min(1,len(boundaries)-1)]+1,end) if boundaries else 0
    if not boundaries:
        return tape,(),()
    return tape[:early],tape[early:end],tape[end:]


def observed_paths():
    path=OUT/"condition-index.json"
    index=read(path) if path.exists() else dict(files=[],attempted_roots=[])
    refs={r["path"]:r for r in index["files"]}
    for tag in ("tail","reserve","bridge"):
        queue_path=OUT/f"{tag}-index.json"
        queue=read(queue_path) if queue_path.exists() else {}
        for ref in queue.get("files",[]):
            assert refs.setdefault(ref["path"],ref)==ref
    files=sorted((RAW/"conditions").rglob("*.json.gz"))
    keys={p.relative_to(ASSET).as_posix() for p in files}
    assert set(refs)<=keys
    return [(p,refs.get(p.relative_to(ASSET).as_posix())) for p in files],index


def verified_arrays(roots,plan,gate):
    started=perf_counter()
    ix={r["id"]:i for i,r in enumerate(roots)}
    shape=(len(roots),len(NAMES),2,DRAWS)
    hp=np.full(shape,np.nan)
    potions=np.full(shape,np.nan)
    cost=np.full(shape,np.nan)
    tape=np.full(shape,None,dtype=object)
    cuts=np.full(shape,None,dtype=object)
    seen=set()
    refs=[]
    rollup=defaultdict(Counter)
    last_steps=defaultdict(list)
    witness=[]
    counters=Counter()
    listed,index=observed_paths()
    board_sha={k:native_digest(v) for k,v in gate["roots"].items()}
    for path,ref in listed:
        raw=path.read_bytes()
        observed=dict(path=path.relative_to(ASSET).as_posix(),bytes=len(raw),sha256=sha256(raw).hexdigest())
        if ref is not None:
            assert ref==observed,path
        refs.append(observed)
        shard=orjson.loads(decompress(raw))
        r=ix[shard["root"]]
        name=shard["policy"]
        m=NAMES.index(name)
        s=("A","B").index(shard["phase"])
        root=roots[r]
        assert shard["seed"]==root["seed"] and shard["public_sha"]==board_sha[root["id"]]
        assert shard["identity"]==plan["policies"][name]["strategy_sha"]
        assert [z["index"] for z in shard["rows"]]==list(range(shard["first"],shard["first"]+len(shard["rows"])))
        totals=rollup[root["room"],name]
        totals.update(shards=1,proof_s=shard["proof_s"],shard_s=shard["wall_s"])
        for row in shard["rows"]:
            j=row["index"]
            slot=(r,m,s,j)
            assert slot not in seen and row["key"]==root["conditions"][shard["phase"]][j]
            seen.add(slot)
            bucket=row["status"] if row["verified"] else (
                "unverified:replay_"+row["proof"]["status"] if "proof" in row else "unverified:"+row["status"])
            counters[(root["room"],name,bucket)]+=1
            timing=row["timing"]
            cost[slot]=timing["play_s"]+timing.get("load_s",0.)+timing.get("capture_s",0.)+shard["proof_s"]/len(shard["rows"])
            totals.update(timing)
            totals.update(routes=1,steps=row.get("steps",0),menus=row.get("menu_count",0),transitions=row.get("transitions",0))
            # Maximum consecutive deferrals is not additive.
            totals["maximum_terminal_streak"]=max(totals["maximum_terminal_streak"],timing.get("terminal_longest",0))
            deferrals=row.get("terminal_deferrals",[])
            totals.update(deferral_routes=bool(deferrals),deferral_events=len(deferrals))
            if row["verified"]:
                f=row["fight"]
                assert native_proof_matches(row["proof"],f)
                assert f["entry"]==root["hp"] and f["enc"]==root["encounter"] and f["before"]==root["before"]
                assert row["hp"]==f["hp"] and row["win"]==(row["hp"]>0) and row["potions"]==f["potions"]
                hp[slot]=row["hp"]
                potions[slot]=row["potions"]
                tape[slot],cuts[slot],stall,repeat=physical_evidence(f)
                totals["max_consecutive_C_no_HP_change"]=max(totals["max_consecutive_C_no_HP_change"],stall)
                totals["max_consecutive_same_public_C"]=max(totals["max_consecutive_same_public_C"],repeat)
                last_steps[root["room"],name].append(row["steps"])
                for e in deferrals:
                    gain=row["hp"]-e["available"]
                    totals["deferral_higher" if gain>0 else ("deferral_lower" if gain<0 else "deferral_equal")]+=1
            else:
                assert row["hp"] is None
                stall=repeat=0
            if not row["verified"] or deferrals or repeat>=3 or row.get("steps",0)>=150:
                witness.append(dict(root=root["id"],room=root["room"],policy=name,phase=shard["phase"],
                            index=j,key=row["key"],status=bucket,hp=row["hp"],steps=row.get("steps"),
                            no_hp_progress=stall,identical_public_C=repeat,deferrals=deferrals,
                            terminal_consecutive=timing.get("terminal_longest",0),asset=observed["path"]))
    for k,values in last_steps.items():
        rollup[k].update(actions_median=float(np.median(values)),actions_p95=float(np.quantile(values,.95)),
                         actions_max=int(max(values)))
    path=RAW/"anomalies-and-deferrals.json.gz"
    save(path,witness)
    if len(refs)==len(index.get("files",())):
        for status,count in index.get("totals",{}).items():
            if not status.startswith("unverified"):
                assert sum(n for (*_,s),n in counters.items() if s==status)==count
    summary=dict(files=refs,revalidated=int(np.isfinite(hp).sum()),attempted=len(seen),planned=hp.size,
           rows_by_status=[dict(room=k[0],policy=k[1],status=k[2],count=v) for k,v in sorted(counters.items())],
           timing=[dict(room=k[0],policy=k[1],**v) for k,v in sorted(rollup.items())],
           cases=pin(path),conditional_wall_s=index.get("elapsed"),elapsed=perf_counter()-started,
           termination_stops=index.get("termination_stops",{}))
    save(OUT/"replay-index.json",summary)
    print("independent proof recheck",summary["revalidated"],"of",summary["attempted"],"attempts",flush=True)
    return hp,potions,cost,tape,cuts,summary
