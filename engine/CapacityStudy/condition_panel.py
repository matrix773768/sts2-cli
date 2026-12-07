"""New-world condition roots, blind label production, and groupwise recovery."""
from argparse import ArgumentParser
from collections import Counter,defaultdict,deque
from concurrent.futures import ThreadPoolExecutor
from itertools import zip_longest
from time import perf_counter,time

from capacity_study import OUT,RAW,cutoff,read,receipt,save,seal,sha,verify_asset
from native_eval import frozen_assets,key,p
from source_worlds import ROOMS,rank
from conditional import OldCRuntimes,candidates,setup
from estimate import get,sample,verify
from pipeline import digest
import pipeline

TARGET=256
DRAWS=16
WAVE=16


def runtimes():
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    return OldCRuntimes(frozen_assets())


def screening_queue(role,entries):
    by_enc=defaultdict(list)
    for e in entries:
        if e["job"]["room"]==role:
            by_enc[e["job"]["enc"]].append(e)
    groups=[sorted(v,key=lambda e:rank("source-fight",role,k,key(e))) for k,v in sorted(by_enc.items())]
    return deque(e for group in zip_longest(*groups) for e in group if e is not None)


def screening(entry, runtime):
    seed,offset=key(entry)
    unique=f"{seed}:{offset}"
    path=RAW/"condition/screen"/f"{seed}-{offset}.json.gz"
    if path.is_file():
        return read(path)
    req=entry["job"]
    started=perf_counter()
    try:
        w,_,_=runtime.run(req,engine="reference")
        if len(w["settled"])!=1:
            ans=dict(id=unique,world=seed,room=req["room"],enc=req["enc"],failure=w["status"])
        else:
            fight,=w["settled"]
            physical=[x[1] for x in fight["actions"]]
            menus=sorted(w["search_log"],key=lambda m:rank("prospective-query",unique,m["step"]))
            ans=dict(id=unique,world=seed,room=req["room"],enc=req["enc"],failure="no four distinct complete candidates",
                     menus_seen=len(menus),menu_size=dict(Counter(m["count"] for m in menus)),
                     no_reference=sum(not m["has_reference"] for m in menus))
            for menu in menus:
                chosen=candidates(menu)
                if not chosen:
                    continue
                step=menu["step"]
                assert physical[step:step+len(chosen[0]["path"])]==chosen[0]["path"]
                q=dict(req,prefix=req["prefix"]+physical[:step])
                root=dict(id=f"{unique}:{step}",job=q,entry_step=offset,source=entry["source"])
                public,m,timing=setup(runtime,root)
                assert m["options"]==menu["options"] and m["chosen"]==menu["chosen"]
                assert candidates(m)==chosen
                ans=dict(id=unique,world=seed,room=req["room"],enc=req["enc"],root=root,
                         public_hash=digest(public),deck=public["deck"],candidates=chosen,
                         menu=dict(complete=m["count"],stats=m["stats"],options=m["options"]),
                         setup=timing,menus_seen=len(menus))
                break
    except Exception as exc:
        runtime.reset()
        ans=dict(id=unique,world=seed,room=req["room"],enc=req["enc"],failure=repr(exc))
    save(path,dict(ans,wall_s=perf_counter()-started))
    return read(path)


def plan(lanes):
    target=OUT/"condition-plan.json"
    if target.is_file():
        verify_asset(read(target)["raw"])
        return
    start=perf_counter()
    src=sorted((OUT/"sources"/"condition").glob("wave-*.json.gz"))
    if not src:
        raise RuntimeError("Natural condition sources are not yet available")
    entries=[e for path in src for e in read(path)["entries"]]
    available={r:screening_queue(r,entries) for r in ROOMS}
    retained={r:[] for r in ROOMS}
    failures=Counter()
    tried=Counter()
    used=set()
    rt=runtimes()
    try:
        with ThreadPoolExecutor(lanes) as pool:
            while any(available[r] and len(retained[r])<TARGET for r in ROOMS):
                if time()+180>=cutoff("eval_stop"):
                    break
                group,pending=[],set()
                for room in ROOMS:
                    for _ in range(min(WAVE//2,TARGET-len(retained[room]))):
                        while available[room]:
                            e=available[room].popleft()
                            seed=e["job"]["seed"]
                            if seed not in used and seed not in pending:
                                pending.add(seed)
                                group.append(e)
                                break
                for card in pool.map(lambda e:screening(e,rt),group):
                    room=card["room"]
                    tried[room]+=1
                    if "failure" in card:
                        failures[card["failure"]]+=1
                    else:
                        retained[room].append(card)
                        used.add(card["world"])
                if sum(tried.values())%64==0:
                    print("Condition screening",dict(tried),{r:len(v) for r,v in retained.items()},flush=True)
    finally:
        rt.close()
    found={r:len(v) for r,v in retained.items()}
    # Keep intermediate screen decisions so more prospective waves can be added.
    if any(found[r]<TARGET for r in ROOMS) and time()+1800<cutoff("eval_stop"):
        save(OUT/"condition-screen-progress.json",dict(failed=dict(failures),screened=dict(tried),valid=found))
        raise RuntimeError(f"Need additional disjoint source waves: {found}")
    n=min(found.values())
    assert n>0
    # Alternate rooms in every rollout allocation wave.
    rows=[e for pair in zip(*(retained[r][:n] for r in ROOMS),strict=True) for e in pair]
    assert len({x["world"] for x in rows})==2*n
    file=RAW/"condition"/"plan.json.gz"
    save(file,dict(rows=rows,source=rt.fingerprints,draws=DRAWS,source_manifest_sha256=sha(OUT/"source-freeze.json"),
                  input_waves={path.name:sha(path) for path in src},screened=dict(tried),failed=dict(failures)))
    save(target,dict(raw=receipt(file),rooms=dict(Counter(r["room"] for r in rows)),
                    encounters=dict(Counter(r["enc"] for r in rows)),failed=dict(failures),screened=dict(tried),
                    wall_s=perf_counter()-start,roots=len(rows),base_slots=len(rows)*4*32))
    print("Frozen independent condition roots",len(rows),dict(Counter(r["enc"] for r in rows)),flush=True)


def condition_root(rt, card, tier, n):
    root=card["root"]
    unique=root["id"].replace(":","-")
    path=RAW/"condition"/tier/f"{unique}.json.gz"
    plan_hash=sha(OUT/"condition-plan.json")
    if path.exists():
        data=read(path)
        assert data["plan"]==plan_hash and data["root"]==root["id"] and data["n"]==n
        return data,receipt(path)
    started=perf_counter()
    public,menu,prooftime=setup(rt,root)
    assert digest(public)==card["public_hash"] and candidates(menu)==card["candidates"]
    first=0 if tier=="base" else DRAWS
    fairness=None
    if tier=="base":
        chosen=card["candidates"][1]
        seed=sample(root,"capacity1-invariance",0)
        prior=sample(root,"capacity1-hidden-perturbation",0)
        same,check=get(rt,root,chosen,seed,public,witness=True)
        alternate,_=get(rt,root,chosen,seed,public,perturb=prior,witness=True)
        compare=("status","fight","first_research_step","first_research_menu","observe")
        assert all(same.get(k)==alternate.get(k) for k in compare)
        assert check
        verify(rt,[same],[check])
        assert same["verified"]
        fairness=dict(sample=seed,perturbation=prior,proof=same["proof"])
    payload,keys,proof_s={},set(),{}
    for batch in ("capacity1-choice","capacity1-recheck"):
        raw, checks=[],[]
        for draw in range(first,first+n):
            seed=sample(root,batch,draw)
            assert seed not in keys
            keys.add(seed)
            for cond in card["candidates"]:
                observed,check=get(rt,root,cond,seed,public)
                raw.append(dict(observed,draw=draw))
                if check:
                    checks.append(check)
        proof_s[batch]=verify(rt,raw,checks)
        payload[batch]=raw
    obj=dict(root=root["id"],plan=plan_hash,room=card["room"],world=card["world"],enc=card["enc"],
             n=n,batches=payload,proof_worker_s=proof_s,fairness=fairness,setup=prooftime,wall_s=perf_counter()-started)
    save(path,obj)
    return obj,receipt(path)


def run_labels(tier,lanes,max_waves=None):
    root_path=OUT/"condition-plan.json"
    plan_info=read(root_path)
    cards=read(verify_asset(plan_info["raw"]))["rows"]
    if tier=="extension":
        baseline=read(OUT/"condition-base-end.json")
        assert baseline["roots"]==len(cards)
        budget_s=1.25*baseline["wall_s"]+70*60
        proposal=dict(roots=len(cards),basis_sha256=sha(OUT/"condition-base-end.json"),
                      reserve_s=70*60,estimate_s=budget_s-70*60,decision="uniform 32+32")
        decision=OUT/"condition-extension-allocation.json"
        if decision.exists():
            assert read(decision)==proposal
        else:
            if time()+budget_s>=cutoff("eval_stop"):
                save(OUT/"condition-extension-skipped.json",dict(reason="clock and actual throughput",estimated_s=budget_s))
                return
            seal(decision,proposal)
    done=OUT/f"condition-{tier}-end.json"
    if done.exists():
        return
    paths,counts,rooms,failures=[],Counter(),Counter(),[]
    progress=OUT/f"condition-{tier}-progress.json"
    prior=read(progress) if progress.is_file() else {}
    previous_wall=prior.get("wall_s",0.)
    runtime=runtimes()
    slot_wall=0.
    start=perf_counter()
    def worker(card):
        for retry in range(2):
            try:
                return condition_root(runtime,card,tier,DRAWS),None
            except Exception as exc:
                runtime.reset()
                error=repr(exc)
        return None,dict(root=card["root"]["id"],error=error)
    try:
        with ThreadPoolExecutor(lanes) as pool:
            for wave_number,i in enumerate(range(0,len(cards),WAVE)):
                if max_waves is not None and wave_number>=max_waves:
                    break
                if (OUT/"pause-conditions.json").exists():
                    break
                remaining=cutoff("eval_stop")-time()
                typical=slot_wall/max(1,len(paths))*WAVE
                if remaining<max(180.,2*typical+60.):
                    break
                began=perf_counter()
                for value,failure in pool.map(worker,cards[i:i+WAVE]):
                    if failure:
                        failures.append(failure)
                        continue
                    data,pin=value
                    paths.append(pin)
                    rooms[data["room"]]+=1
                    for rows in data["batches"].values():
                        counts.update(executed=len(rows),verified=sum(r["verified"] for r in rows),
                                      rejected=sum(not r["verified"] for r in rows))
                slot_wall+=perf_counter()-began
                proof=dict(plan=sha(root_path),tier=tier,rooms=dict(rooms),slots=dict(counts),roots=len(paths),
                           planned_roots=len(cards),failures=failures,files=paths,wall_s=previous_wall+perf_counter()-start,
                           lanes=lanes,duration_note="includes checking prior completed shards on resume")
                save(progress,proof)
                print("Blind labels",tier,len(paths),dict(counts),round(proof["wall_s"],1),flush=True)
    finally:
        runtime.close()
    if len(paths)==len(cards):
        save(done,proof)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("phase",choices=("plan","base","extension"))
    cli.add_argument("--lanes",type=int,default=4)
    cli.add_argument("--max-waves",type=int)
    opts=cli.parse_args()
    if opts.phase=="plan":
        plan(opts.lanes)
    else:
        run_labels(opts.phase,opts.lanes,opts.max_waves)
