"""Counterbalanced native Act-I trials with durable assignment and independent replay."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from multiprocessing.util import Finalize
import os
import sys
from time import perf_counter,sleep,time,time_ns
import traceback

from act_portfolio_paths import ARMS, ASSET, FIRST, JB, MINIMUM, ORDINARY_ROOMS, OUT, P5B, PAIR_CHUNK, PILOT_FIRST, RAW, REPO, TARGET, TEACHER_B, WAVE, WORKERS, cutoff, digest, pin, read, save
from act_portfolio_runtime import Session,lock,p,teacher_for
from shared_battle import original
from special_portfolio_data import get

LIVE=None
POLICY=None
PILOT_COUNT=16


def seed_order():
    old=read(P5B/"source-contract.json")
    ranges={tuple(x) for x in old["isolation"]["ranges"]}
    ranges.add((old["first"],old["max_worlds"]))
    experiments=REPO/"experiments"
    for name in ("m1-rep-12h-night/protocol.json","m1-rep-12b-night/protocol.json"):
        ranges.update(tuple(x) for x in read(experiments/name).get("splits",{}).values())
    indexed=read(experiments/"m1-rep-12-temp-2c-night/first/run/worlds.json")
    ranges.update(tuple(x) for x in indexed["ranges"].values())
    for k,(lo,hi) in ((k,v) for k,v in read(experiments/"m1-rep-10a/contract.json").items()
                     if k in ("training_worlds","development_donors","development_full","confirmation_donors","confirmation_full")):
        ranges.add((lo,hi-lo+1))
    for lo,count in ((FIRST,TARGET),(PILOT_FIRST,PILOT_COUNT)):
        assert not any(lo<b+n and b<lo+count for b,n in ranges)
    order=sorted(range(FIRST,FIRST+TARGET),key=lambda s:digest(["5c-formal-order-v1",s]))
    receipt=dict(panel=order,order_sha=digest(order),first=FIRST,target=TARGET,minimum=MINIMUM,
                 pilot=[s for s in range(PILOT_FIRST,PILOT_FIRST+PILOT_COUNT)],excluded_ranges=sorted(ranges),
                 waves=[dict(number=i//WAVE,first=i,count=min(WAVE,len(order)-i),
                             run_order=ARMS if (i//WAVE)%2==0 else ARMS[::-1]) for i in range(0,len(order),WAVE)],
                 assignment="durable whole wave before dispatch; pending rows on deadline remain in the assigned denominator",
                 soft_stop="stop launching a wave when fewer than 100 seconds or 1.25× largest of the last three complete waves remain",
                 workers=WORKERS,chunk=PAIR_CHUNK)
    path=OUT/"world-plan.json"
    if path.exists():
        assert digest(read(path))==digest(receipt)
    else:
        save(path,receipt)
    return receipt


def start(warm=None):
    global LIVE,POLICY
    POLICY=read(OUT/"policy-lock.json")
    LIVE=Session(POLICY)
    Finalize(None,LIVE.close,exitpriority=20)
    if warm is not None:
        t=perf_counter()
        r={a:LIVE.play(PILOT_FIRST,a) for a in ARMS}
        assert all(v["world"]["tape"] and not v["native"]["invalid"] for v in r.values())
        save(warm/f"{os.getpid()}.json",dict(pid=os.getpid(),warm_s=perf_counter()-t,weight_load_ns=LIVE.load,
             seed=PILOT_FIRST,native={a:v["world"]["hash"] for a,v in r.items()}))


def prove(rows):
    worlds=[r["world"] for r in rows if "world" in r]
    exe=ASSET/POLICY["full_proof"]["path"]
    try:
        verified=p.tape_audit.verify(worlds,exe) if worlds else []
    except Exception:
        verified=[]
        for item in worlds:
            try:
                one,=p.tape_audit.verify([item],exe)
            except Exception:
                one=dict(world=item["world"],error=traceback.format_exc())
            verified.append(one)
    return dict(zip((x["world"] for x in worlds),verified,strict=True))


def get_result(seed,arm):
    try:
        r=LIVE.play(seed,arm)
    except Exception:
        error=traceback.format_exc()
        try:
            LIVE.reset()
        except (OSError,RuntimeError):
            error+="\nNative restart cleanup:\n"+traceback.format_exc()
        return dict(seed=seed,arm=arm,status="EngineeringFailure",error=error)
    w=r["world"]
    status=w["status"]
    if r["native"]["invalid"]:
        status="SearchContractFailure"
    return dict(r,seed=seed,arm=arm,status=status)


def run_shard(task):
    wave,arm,seeds=task
    dest=RAW/"runs"/f"{wave:02}"/arm/f"{seeds[0]}.json.gz"
    identity=digest([arm,seeds,POLICY["collector"],POLICY["teachers"],POLICY["outside"]])
    if dest.is_file():
        r=read(dest)
        assert r["identity"]==identity
        return pin(dest),r["summary"],True
    t=perf_counter()
    rows=[get_result(seed,arm) for seed in seeds]
    q=Counter(x["status"] for x in rows)
    summary=dict(elapsed=perf_counter()-t,count=len(rows),native=len([r for r in rows if "world" in r]),status=q)
    save(dest,dict(identity=identity,rows=rows,summary=summary))
    return pin(dest),summary,False


def proof_shard(ref):
    source=get(ref)
    path=ASSET/ref["path"]
    dest=path.with_name(path.name.replace(".json.gz","-proof.json.gz"))
    if dest.is_file():
        q=read(dest)
        assert q["source"]==ref
        return pin(dest),q["summary"]
    t=perf_counter()
    r=prove(source["rows"])
    v=sum("error" not in p for p in r.values())
    summary=dict(expected=len(source["rows"]),verified=v,native=len(r),proof_errors=len(r)-v,elapsed=perf_counter()-t)
    save(dest,dict(source=ref,rows=r,summary=summary))
    return pin(dest),summary


def equivalent(a,b):
    u,v=a["world"],b["world"]
    fields=("world","status","boss","reached","steps","hash","tape","cards","maps","settled","picks",
            "all_card_picks","end","unsupported","terminal_inventory")
    assert all(u[k]==v[k] for k in fields)
    assert a["menu_sha"]==b["menu_sha"] and a["native"]["invalid"]==b["native"]["invalid"]==0


def full_probe(item):
    s,compare=item
    outcomes={arm:LIVE.play(s,arm,diagnostic=True) for arm in ARMS}
    for a,r in outcomes.items():
        w=r["world"]
        assert w["status"] in ("Death","Boss1Clear","PolicyNavigationLoop","Truncated") and not r["native"]["invalid"],(
            s,a,w["status"],w["unsupported"],r["native"]["invalid"])
        assert all(x["teacher"]==teacher_for(a,x["room"]) for x in r["dispatch"])
    result={a:prove([r])[s] for a,r in outcomes.items()}
    assert all("error" not in x for x in result.values()),result
    if compare:
        old=LIVE.play(s,"A",external=POLICY["runtime"]["reference"],fixed=JB,diagnostic=True)
        equivalent(outcomes["A"],old)
    return dict(seed=s,arms=outcomes,proof=result,old_full_exact=compare)


def fight_probe(case):
    e,fixed,pre_hand=case
    job=e["job"]
    a=LIVE.play(job,"B-Hard",diagnostic=True)
    old=LIVE.play(job,"A",external=POLICY["runtime"]["reference"],fixed=fixed,diagnostic=True)
    equivalent(a,old)
    f,=a["world"]["settled"]
    assert a["dispatch"] and all(x["teacher"]==fixed for x in a["dispatch"])
    if pre_hand:
        assert a["dispatch"][0]["pending_choice"] and a["dispatch"][0]["hand"]==0
    physical=ASSET/POLICY["runtime"]["physical"]["path"]
    r,=p.sim([dict(job,open=True,search=False,force=[v[1] for v in f["actions"]])],physical)
    assert r["hash"]==a["world"]["hash"] and r["settled"]==[f]
    return dict(seed=job["seed"],room=job["room"],fixed=fixed,pre_hand=pre_hand,routed=a,previous=old,proof=r["settled"])


def pilot():
    lock()
    plan=seed_order()
    natural,_=original("Natural")
    ordinals=[next(e for e in natural if e["job"]["room"]==c) for c in ("Weak","Normal")]
    h=get(read(P5B/"entrance-plan.json")["roster"])
    pending={r["id"] for r in read(P5B/"opening-exclusions.json")}
    hard=[next(e for e in h if e["room"]==r and e["id"] not in pending) for r in ("Elite","Boss")]
    cases=[(e,JB,False) for e in ordinals]+[(e,TEACHER_B,False) for e in hard]+[(e,TEACHER_B,True) for e in h if e["id"] in pending]
    t=perf_counter()
    with ProcessPoolExecutor(WORKERS,initializer=start) as pool:
        local=list(pool.map(fight_probe,cases))
        full=list(pool.map(full_probe,[(s,i<4) for i,s in enumerate(plan["pilot"])]))
    dest=RAW/"pilot.json.gz"
    save(dest,dict(battles=local,full=full))
    statuses={arm:Counter(r["arms"][arm]["world"]["status"] for r in full) for arm in ARMS}
    reward_projection_fallbacks={arm:sum(r["arms"][arm]["world"]["unsupported"] for r in full) for arm in ARMS}
    assert all(sum(v[k] for k in ("PolicyNavigationLoop","Truncated"))<2 for v in statuses.values()),statuses
    save(OUT/"pilot.json",dict(passed=True,file=pin(dest),whole_attempts=2*len(full),battles=len(local),
         full_reference=sum(r["old_full_exact"] for r in full),pre_hand=sum(r["pre_hand"] for r in local),elapsed=perf_counter()-t,
         statuses=statuses,reward_projection_fallbacks=reward_projection_fallbacks))
    print("5C pilot",len(local),"fixed battle references;",2*len(full),"native whole runs, all replayed",flush=True)


def run():
    assert read(OUT/"pilot.json")["passed"]
    plan=seed_order()
    path=OUT/"production.json"
    status=read(path) if path.is_file() else dict(plan=plan["order_sha"],planned=len(plan["panel"]),waves=[],warm=[],completed_pairs=0)
    assert status["plan"]==plan["order_sha"]
    barrier=RAW/"warm"/str(time_ns())
    barrier.mkdir(parents=True)
    with ProcessPoolExecutor(WORKERS,initializer=start,initargs=(barrier,)) as pool:
        wake=[pool.submit(int,0) for _ in range(WORKERS)]
        end=min(time()+140,cutoff("run")-180)
        while len(list(barrier.glob("*.json")))<WORKERS:
            if any(x.done() and x.exception() is not None for x in wake):
                for f in wake:
                    f.result()
            assert time()<end,"working set warmup did not complete"
            sleep(.25)
        for f in wake:
            f.result()
        status["warm"].extend(pin(p) for p in sorted(barrier.glob("*.json")))
        save(path,status)
        for spec in plan["waves"]:
            i=spec["number"]
            if len(status["waves"])>i and status["waves"][i].get("complete"):
                continue
            previous=[v["wall"] for v in status["waves"][-3:] if v.get("complete")]
            if time()+max(100.,1.25*max(previous,default=65.))>=cutoff("run"):
                break
            seeds=plan["panel"][spec["first"]:spec["first"]+spec["count"]]
            slices=[seeds[j:j+PAIR_CHUNK] for j in range(0,len(seeds),PAIR_CHUNK)]
            if len(status["waves"])==i:
                status["waves"].append(dict(spec,seeds=seeds,execution={},proof={},assigned_at=time(),complete=False))
            wave=status["waves"][i]
            assert wave["seeds"]==seeds
            save(path,status)
            started=perf_counter()
            for arm in spec["run_order"]:
                if arm in wave["execution"]:
                    continue
                t=perf_counter()
                packets=list(pool.map(run_shard,[(i,arm,g) for g in slices]))
                totals=Counter()
                for _,q,_ in packets:
                    totals.update(q["status"])
                wave["execution"][arm]=dict(files=[r for r,_,_ in packets],wall=perf_counter()-t,
                     count=sum(q["count"] for _,q,_ in packets),status=totals,recovered=sum(old for _,_,old in packets))
                save(path,status)
            for arm in spec["run_order"]:
                if arm in wave["proof"]:
                    continue
                t=perf_counter()
                packets=list(pool.map(proof_shard,wave["execution"][arm]["files"]))
                wave["proof"][arm]=dict(files=[r for r,_ in packets],wall=perf_counter()-t,
                     verified=sum(q["verified"] for _,q in packets),errors=sum(q["proof_errors"] for _,q in packets))
                save(path,status)
            wave.update(complete=True,wall=perf_counter()-started)
            status["completed_pairs"]+=len(seeds)
            save(path,status)
            print("5C paired starts",status["completed_pairs"],"/",TARGET,"wave seconds",round(wave["wall"],1),
                  "proof errors",sum(p["errors"] for p in wave["proof"].values()),flush=True)


if __name__=="__main__":
    pilot() if sys.argv[1:]==["--pilot"] else run()
