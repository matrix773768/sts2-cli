"""Independent first-act pairs using the frozen PORTFOLIO-5C room dispatcher."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
import sys
from pathlib import Path
from time import perf_counter,time
import traceback
from types import SimpleNamespace

from e_paths import ARMS,HERE,OUT,RAW,REPO,cutoff,read,receipt,save,seal,sha,verify_asset
from e_evaluate import target_model
from native_eval import lane_for
from confirmation import world_ci
from source_worlds import rank

sys.path.append(str(HERE.with_name("ExplorationLoop")))
import act_portfolio_runtime as routing

PILOT_FIRST=3986248000
START=3986240000
ROUTE=REPO/"experiments/m1-rep-15-portfolio-5c"
BASELINE=routing.JB
WORK=None
POLICY=None


class Adapter(routing.Session):
    def __init__(self,policy):
        self.policy=policy
        self.workers={}
        self.load={}
        self.last=None
        def model(name,pin):
            return lane_for(target_model(name,pin))
        self.bank=SimpleNamespace(policies={BASELINE:model("J_B_2048",policy["jb"]),
                   routing.TEACHER_B:model(policy["challenger"],policy["hard"])},outside=routing.p.native.scorer())


def worker(policy):
    global WORK,POLICY
    routing.RAW=RAW/"route"
    folder=routing.RAW/"native"
    folder.mkdir(parents=True,exist_ok=True)
    routing.pipeline.RAW=routing.p.native.LOG=routing.p.wire.LOG=folder
    routing.p.torch.set_num_threads(1)
    routing.TEACHER_B=policy["challenger"]
    POLICY=policy
    WORK=Adapter(policy)
    Finalize(None,WORK.close,exitpriority=20)


def pack(out,proof):
    w=out["world"]
    valid=proof is not None and "error" not in proof and out["native"]["invalid"]==0
    return dict(seed=w["world"],status=w["status"],reached=bool(w["reached"]),boss=w["boss"],
                clear=w["status"]=="Boss1Clear" and valid,dead=w["status"]=="Death" and valid,verified=valid,
                damage=int(proof["loss"]) if valid and "loss" in proof else None,
                potions=sum(proof["drinks"]) if valid else None,seconds=out["wall"],
                invalid=out["native"]["invalid"],steps=w["steps"],search=out["native"]["transitions"],
                Hard_scores=sum(x["calls"] for x in out["dispatch"] if x["room"] in {"Elite","Boss"}),
                unknown=sum(x["calls"] for x in out["dispatch"] if x["unknown"]),
                final_hp=proof.get("boss_hp") if valid else None)


def shard(item):
    label,first,seeds=item
    path=RAW/"route"/label/f"{first:04}.json.gz"
    if path.exists():
        raw=read(path)
        assert raw["seeds"]==list(seeds)
        return receipt(path),raw["summary"]
    worlds={}
    errors=[]
    started=perf_counter()
    for seed in seeds:
        worlds[seed]={}
        order=("A","B-Hard") if seed%2==0 else ("B-Hard","A")
        for arm in order:
            try:
                result=WORK.play(seed,arm)
                for x in result["dispatch"]:
                    expected=POLICY["challenger"] if arm=="B-Hard" and x["room"] in {"Elite","Boss"} else BASELINE
                    assert x["teacher"]==expected
                worlds[seed][arm]=result
            except Exception:
                errors.append(dict(seed=seed,arm=arm,error=traceback.format_exc()))
                WORK.reset()
    verified={}
    for arm in ("A","B-Hard"):
        batch=[q[arm]["world"] for q in worlds.values() if arm in q]
        original=verify_asset(POLICY["full_proof"])
        try:
            checks=routing.p.tape_audit.verify(batch,original) if batch else []
        except Exception:
            checks=[]
            for w in batch:
                try:
                    v,=routing.p.tape_audit.verify([w],original)
                except Exception:
                    v=dict(world=w["world"],error=traceback.format_exc())
                checks.append(v)
        verified[arm]={x["world"]:x for x in checks}
    rows={}
    for s,data in worlds.items():
        rows[s]={arm:pack(w,verified[arm].get(s)) for arm,w in data.items()}
    summary=dict(seeds=len(seeds),complete_pairs=sum(len(o)==2 and all(x["verified"] for x in o.values()) for o in rows.values()),
                 errors=len(errors),worker_s=perf_counter()-started)
    save(path,dict(seeds=list(seeds),summary=summary,rows=rows,worlds=worlds,proof=verified,errors=errors))
    return receipt(path),summary


def observed(refs):
    rows={}
    for f in refs:
        data=read(verify_asset(f))
        rows.update(data["rows"])
    paired=[]
    status={}
    for arm in ("A","B-Hard"):
        proof=[g[arm] for g in rows.values() if arm in g]
        verified=[r for r in proof if r["verified"]]
        damage=[r["damage"] for r in verified if r["damage"] is not None]
        flags=Counter(r["status"] for r in proof)
        status[arm]=dict(assigned=len(rows),returned=len(proof),verified=len(verified),
                         statuses=dict(flags),cleared=sum(r["clear"] for r in proof),boss=sum(r["reached"] for r in proof),
                         dead=sum(r["dead"] for r in proof),seconds=sum(r["seconds"] for r in proof),
                         damage=sum(damage),damage_count=len(damage),potions=sum(r["potions"] for r in verified),
                         invalid=sum(r["invalid"] for r in proof),
                         native_transitions=sum(r["search"] for r in proof))
    for s,group in sorted(rows.items()):
        if all(a in group and group[a]["verified"] for a in ("A","B-Hard")):
            paired.append((int(s),group["B-Hard"],group["A"]))
    metrics={field:world_ci([(seed,"",float(a[field])-float(b[field])) for seed,a,b in paired
                             if a[field] is not None and b[field] is not None])
             for field in ("clear","reached","dead","damage","potions","seconds","search")}
    return dict(pairs=len(paired),assigned=len(rows),arms=status,paired=metrics)


def main(workers):
    selected=read(OUT/"selection.json")
    challenge=selected["route_candidate"]
    if challenge is None:
        save(OUT/"act1-route-skipped.json",dict(reason="no prespecified positive Hard development arm"))
        return
    original=read(ROUTE/"policy-lock.json")
    policy=dict(challenger=challenge,hard=selected["points"][challenge]["weight"],jb=selected["J_B"],
                collector=original["collector"],full_proof=original["full_proof"],outside=original["outside"],
                original_lock=sha(ROUTE/"policy-lock.json"),selection=sha(OUT/"selection.json"))
    for k in ("hard","jb","collector","full_proof"):
        verify_asset(policy[k])
    outside={name:verify_asset(pin).resolve() for name,pin in policy["outside"].items()}
    assert outside["outside"]==(routing.p.native.OUTSIDE/"capacity.bin").resolve()
    assert outside["outside_metadata"]==(routing.p.native.OUTSIDE/"capacity.json").resolve()
    assert outside["combat"]==(routing.p.native.W/"capacity.bin").resolve()
    assert outside["card_rewards"]==verify_asset(routing.p.native.PINS["frozen_best"]).resolve()
    prior=read(OUT/"sources-freeze.json")
    domains=[prior["fresh"],*prior["independent"].values()]
    assert all(START+8192<=x or x+n<=START for x,n in domains)
    seal(OUT/"act1-route-policy.json",policy)
    if time()+10*60>cutoff("eval_stop"):
        save(OUT/"act1-route-skipped.json",dict(reason="insufficient preflight clock"))
        return
    started=perf_counter()
    with ProcessPoolExecutor(max_workers=workers,initializer=worker,initargs=(policy,)) as pool:
        test=list(pool.map(shard,[("pilot",i,range(PILOT_FIRST+i,PILOT_FIRST+i+2)) for i in range(0,16,2)]))
        assert sum(v["complete_pairs"] for _,v in test)>=14
        elapsed=perf_counter()-started
        pilot=OUT/"act1-route-pilot.json"
        if not pilot.exists():
            save(pilot,dict(rows=[x[0] for x in test],wall_s=elapsed,verified=sum(x[1]["complete_pairs"] for x in test)))
        # Use concurrent worker-seconds from the measured pilot to avoid charging one-time process startup per pair.
        total_worker_s=sum(x[1]["worker_s"] for x in test)
        first=OUT/"act1-route-plan.json"
        if first.exists():
            plan=read(first)
        else:
            per_pair=max(total_worker_s/16/workers,.02)
            usable=cutoff("eval_stop")-time()-15*60
            target=next((n for n in (4096,2048,1024) if n*per_pair*1.4<usable),0)
            if not target:
                save(OUT/"act1-route-skipped.json",dict(reason="1024 pairs exceed reserved time",per_pair_s=per_pair))
                return
            plan=dict(target=target,seeds=sorted(range(START,START+target),key=lambda s:rank("CAP1E-act",s)),
                      observed_pair_s=per_pair,policy=sha(OUT/"act1-route-policy.json"),
                      reserve_s=15*60,minimum=1024,time_basis="pilot only; paired world admission frozen before formal outcomes")
            seal(first,plan)
        refs=[]
        waves=[]
        seeds=plan["seeds"]
        for i in range(0,len(seeds),128):
            typical=max((x["seconds"] for x in waves[-3:]),default=128*plan["observed_pair_s"])
            if time()+max(90,1.35*typical+45)>=cutoff("eval_stop"):
                break
            begin=perf_counter()
            block=seeds[i:i+128]
            tasks=[("formal",i+j,block[j:j+4]) for j in range(0,len(block),4)]
            done=list(pool.map(shard,tasks))
            refs.extend(x[0] for x in done)
            waves.append(dict(first=i,complete_pairs=sum(x[1]["complete_pairs"] for x in done),seconds=perf_counter()-begin))
            save(OUT/"act1-route-progress.json",dict(waves=waves,shards=refs,target=plan["target"]))
            print("Act I routing",min(i+128,len(seeds)),len(seeds),sum(x["complete_pairs"] for x in waves),flush=True)
    if refs:
        result=observed(refs)
        save(OUT/"act1-route-results.json",dict(result,actual_wall_s=sum(x["seconds"] for x in waves),
                                                target=plan["target"],challenger=challenge,files=refs))


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--workers",type=int,default=10)
    main(cli.parse_args().workers)
