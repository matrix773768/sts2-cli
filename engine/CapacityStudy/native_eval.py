"""Common-entry O96 battles with verified CPU scoring and independent replay."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from functools import lru_cache
from importlib.util import module_from_spec,spec_from_file_location
from time import perf_counter,time
import threading

import torch

from capacity_study import ARM_ORDER, OUT, RAW, REPO, cutoff, read, receipt, save, sha, verify_asset
from deploy import lane_for,p
from model import architecture
from optimize import stats
from pipeline import Native,digest
from battle import force_replay,result
import pipeline

ROOMS = ("Elite","Boss")
_SPEC = spec_from_file_location("capacity_hard_metrics",REPO/"engine/HardBattle/metrics.py")
_METRICS = module_from_spec(_SPEC)
_SPEC.loader.exec_module(_METRICS)
measure = _METRICS.measure


@lru_cache
def frozen_assets():
    from deploy import assets
    value=assets()
    for k in ("O96","independent","J_B_2048","old_C"):
        verify_asset(value[k])
    return value


def checkpoint(arm, step):
    path=OUT/"points"/arm/f"{step:06}.json"
    note=read(path)
    assert note["arm"]==arm and note["updates"]==step and note["deployment"]
    return note["deployment"]


def target_model(arm,pin):
    if arm in (*ARM_ORDER,):
        data=torch.load(verify_asset(pin),map_location="cpu",weights_only=True)
        ident=data["identity"]
        assert (ident["study"],ident["role"],ident["arm"],ident["contract"]) == (
            "REP-17-CAPACITY-1","CPU-FP32-score",arm,sha(OUT/"training-freeze.json"))
        sd=data["weights"]
        net=architecture(arm)
    else:
        assert pin==frozen_assets()[arm]
        sd=torch.load(verify_asset(pin),map_location="cpu",weights_only=arm!="J_B_2048")["model"]
        net=architecture("W40")
    assert all(t.dtype==torch.float32 and torch.isfinite(t).all() for t in sd.values())
    net.load_state_dict(sd,strict=True)
    return net.eval()


def key(entry):
    j=entry["job"]
    return (int(j["seed"]),len(j["prefix"]))


def battle_tags(log):
    chosen=log.get("chosen")
    winners=[i for i,o in enumerate(log["options"]) if o["end"].get("terminal") is True and o["end"]["hp"]>0]
    return dict(step=log["step"],count=log["count"],reference=log["has_reference"],
                deployed="chosen" in log,choice=log.get("chosen",log.get("score_only")),
                terminal=sum(o["end"].get("terminal") is True for o in log["options"]),
                offered_victories=len(winners), declined_victory=bool(winners and chosen not in winners),
                cap=log["stats"]["steps"]==96,invalid=log["stats"].get("invalid",0),
                stops=log["stats"])


def evaluate(stage,label,entries,arm,pin,lanes=4):
    root=OUT/"battles"/stage/label
    final=root/f"{arm}.json"
    stamp=dict(arm=arm,weight=pin,panel=digest(entries),policy="U5313 + named C + native O96 + independent replay")
    if final.is_file():
        existing=read(final)
        assert existing["identity"]==stamp
        verify_asset(existing["raw"])
        return existing
    local=threading.local()
    workers=[]
    prototype=target_model(arm,pin)
    frozen=frozen_assets()
    engine=verify_asset(frozen["O96"])
    verifier=verify_asset(frozen["independent"])
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    start=perf_counter()

    def get():
        if not hasattr(local,"lane"):
            local.lane=lane_for(deepcopy(prototype))
            assert local.lane.exe==engine
        if not hasattr(local,"worker"):
            local.worker=Native(engine,True)
            workers.append(local.worker)
        return local.lane,local.worker

    def chunk(item):
        ix, block=item
        dest=RAW/"battles"/stage/label/arm/f"{ix:05}.json.gz"
        keys=[list(key(e)) for e in block]
        if dest.exists():
            old=read(dest)
            assert old["keys"]==keys and old["identity"]==stamp
            return old,receipt(dest)
        played, jobs, pending, failed=[],[],[],{}
        for e in block:
            t=perf_counter()
            lane,worker=get()
            lane.clock=Counter()
            req=dict(e["job"],open=True,search=True,transition_limit=96)
            meta=dict(seed=key(e)[0],offset=key(e)[1],room=req["room"],enc=req["enc"],entry=e["entry"])
            try:
                w, menus, _=worker.run(req,lane.score,lane.outer,lane.clock)
                assert all(m["stats"]["steps"]<=96 for m in w["search_log"])
                tags=[battle_tags(m) for m in w["search_log"]]
                meta.update(status=w["status"],menu_tags=tags,seconds=perf_counter()-t,
                            clock=dict(lane.clock),score_count=sum(len(v) for _,_,v in menus),
                            c_forwards=sum(o["end"].get("terminal") is not True for opts,_,_ in menus for o in opts))
                if len(w["settled"])!=1 or any(m["invalid"] for m in tags):
                    failed[key(e)]=dict(meta,verified=False,reason="unsettled or illegal native transition")
                    continue
                played.append(w)
                jobs.append(req)
                pending.append((e,meta))
            except Exception as exc:
                failed[key(e)]=dict(meta,verified=False,reason=repr(exc),seconds=perf_counter()-t)
                try:
                    worker.close()
                finally:
                    workers.remove(worker)
                    del local.worker
        checked={}
        begin=perf_counter()
        if jobs:
            try:
                proofs=force_replay(p,verifier,jobs,played)
            except Exception:
                proofs=[]
                for j,w in zip(jobs,played,strict=True):
                    try:
                        proofs.append(force_replay(p,verifier,[j],[w])[0])
                    except Exception:
                        proofs.append(None)
            for (e, meta),w,proof in zip(pending,played,proofs,strict=True):
                try:
                    assert proof is not None and proof["hash"]==w["hash"]
                    row=result(e,w,proof,{})
                    checked[key(e)]=dict(row,**{k:v for k,v in meta.items() if k not in row},
                                         proof_hash=digest(proof["settled"]))
                except Exception as exc:
                    failed[key(e)]=dict(meta,verified=False,reason=f"Independent replay: {exc!r}")
        rows=[checked.get(key(e)) or failed[key(e)] for e in block]
        data=dict(identity=stamp,keys=keys,records=rows,proof_worker_s=perf_counter()-begin)
        save(dest,data)
        return data,receipt(dest)

    blocks=[(i//8,entries[i:i+8]) for i in range(0,len(entries),8)]
    rows,refs,prooftime=[],[],0.
    try:
        with ThreadPoolExecutor(lanes) as pool:
            for i in range(0,len(blocks),lanes*2):
                if time()+90>=cutoff("eval_stop"):
                    return None
                for data,pin_shard in pool.map(chunk,blocks[i:i+lanes*2]):
                    rows.extend(data["records"])
                    refs.append(pin_shard)
                    prooftime+=data["proof_worker_s"]
    finally:
        for worker in workers:
            worker.close()
    wall=perf_counter()-start
    data_path=RAW/"battles"/stage/label/arm/"all.json.gz"
    save(data_path,rows)
    tags=[m for row in rows for m in row.get("menu_tags",[])]
    completed=[r for r in rows if r["verified"]]
    totals=Counter()
    for m in tags:
        totals.update(fallback=not m["deployed"],no_reference=not m["reference"],cap=m["cap"],invalid=m["invalid"],
                      terminal=m["terminal"],empty=m["count"]==0, menus=1,
                      offered_victories=m.get("offered_victories",0),declined_victory=m.get("declined_victory",False),
                      transitions=m["stops"]["steps"],unprojected=m["stops"].get("uncertain",0))
    repeat=[]
    for r in rows:
        running=peak=0
        for m in r.get("menu_tags",[]):
            running=running+1 if m.get("declined_victory") else 0
            peak=max(peak,running)
        if peak>=2:
            repeat.append(dict(seed=r["seed"],offset=r["offset"],consecutive=peak))
    saved=dict(identity=stamp,raw=receipt(data_path),shards=refs,lanes=lanes,wall_s=wall,proof_worker_s=prooftime,
               attempted=len(rows),verified=len(completed),battles_s=len(completed)/wall,
               seconds=stats([r["seconds"] for r in completed]) if completed else {},
               stats=dict(totals),statuses=dict(Counter(r.get("status","error") for r in rows)),
               scored_candidates=sum(r.get("score_count",0) for r in rows),
               nonterminal_C=sum(r.get("c_forwards",0) for r in rows),
               repeated_offered_victory_declines=repeat,
               failures=[dict(seed=r["seed"],offset=r["offset"],reason=r["reason"]) for r in rows if not r["verified"]])
    save(final,saved)
    print("Battle",stage,label,arm,len(completed),len(rows),round(wall,1),flush=True)
    return saved


def compare(note, reference):
    found=read(verify_asset(note["raw"]))
    base=reference if isinstance(reference,dict) and "raw" not in reference else {
        (r["seed"],r["offset"]):r for r in read(verify_asset(reference["raw"]))}
    slices={}
    for row in found:
        ref=base.get((row["seed"],row["offset"]))
        if row["verified"] and ref and ref["verified"]:
            room=row["room"] if row["room"] in ROOMS else "Ordinary"
            for tag in (room,"Hard" if room in ROOMS else "Natural","All","enc/"+row["enc"]):
                slices.setdefault(tag,[]).append((row,ref))
    return {k:measure(*zip(*pairs),balanced=k=="Hard") for k,pairs in slices.items()
            if k!="Hard" or {v[0]["room"] for v in pairs}==set(ROOMS)}
