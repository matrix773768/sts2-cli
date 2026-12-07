"""Freeze public routing, evaluate real physical worlds, and replay every distinct battle."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from multiprocessing.util import Finalize
from time import perf_counter,perf_counter_ns,sleep,time,time_ns
import os
import sys
import traceback

import numpy as np

import night_portfolio_runtime as runtime
from pipeline import Native,digest as native_digest,p
from route_portfolio_features import vector
from route_portfolio_fit import Forward,actions,public_panel
from scale_portfolio_ledger import physical_evidence
from special_portfolio_data import get
from verify_portfolio_paths import ARMS, ASSET, FIXED, HERE, JB, NAMES, NIGHT, OUT, P2B, P5A, R0, R1, RAW, checked, cutoff, digest, pin, read, save

CHUNK=6
WORKERS=14
BENCH_PER_ENCOUNTER=16
LIVE=None
ROUTER=None
PLAN=None
LAST=None


class Router:
    def __init__(self,release):
        self.catalog=tuple(release["catalog"])
        self.models={name:Forward(release["models"][base]["model"]) for name,base in ((R0,"R0"),(R1,"R1-public"))}
        self.threshold={R0:0.,R1:release["models"]["R1-public"]["selection"]["threshold"]}

    def choose_one(self,public,encounter,room,name):
        if room not in ("Elite","Boss"):
            return dict(teacher=JB,score=None,feature_ns=0,route_ns=0)
        t=perf_counter_ns()
        x=vector(public,encounter,self.catalog,True)[None,:] if name==R1 else None
        a=perf_counter_ns()
        s=self.models[name](x,[encounter])
        i=int(actions(s,self.threshold[name])[0])
        return dict(teacher=NAMES[i],score=[0.,*s[0].tolist()],feature_ns=a-t,route_ns=perf_counter_ns()-a)

    def choose(self,public,encounter,room):
        return {k:self.choose_one(public,encounter,room,k) for k in (R0,R1)}


def sha(path):
    return sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def lock():
    audit=read(P5A/"archive.json")
    assert audit["assets"]==audit["rehashed"] and not audit["errors"]
    for name in ("learning.json","frozen-predictions.json","replay-check.json"):
        assert sha(P5A/name)==audit["ledgers"][name]
    for name in ("route_portfolio_features.py","route_portfolio_fit.py"):
        assert sha(HERE/name)==audit["code"][name]
    book=read(P5A/"frozen-predictions.json")
    assert book["champion"]==R0 and book["model"]==read(P5A/"learning.json")["model"]
    teacher=read(NIGHT/"teachers.json")
    history=read(P2B/"policy-plan.json")
    assert all(teacher[k]==history[k] for k in ("names","policies","actor","reference","proof","conditional"))
    for name in NAMES:
        t=teacher["policies"][name]
        assert t["compatible"] and t["restorable"] and not t["known_termination"] and t["budget"]=="O96"
        assert t["contract"]["actor"]=="U5313" and not t["contract"]["r_admission"]
        checked(t["weight"])
    for name in ("actor","reference","physical","proof"):
        checked(teacher[name])
    release=get(book["model"])["Hard"]
    r=Router(release)
    sources=public_panel()
    expected=book["panel"]
    receipts=[]
    error=0.
    for a,b in zip(sources,expected,strict=True):
        assert a["id"]==b["id"] and a["encounter"]==b["encounter"]
        routes=r.choose(a["public"],a["encounter"],a["room"])
        for name,value in routes.items():
            assert NAMES.index(value["teacher"])==b["choices"][name]
            family="R0" if name==R0 else "R1-public"
            error=max(error,max(abs(u-v) for u,v in zip(value["score"][1:],b["prediction"][family],strict=True)))
        receipts.append(dict(id=a["id"],selected={k:v["teacher"] for k,v in routes.items()}))
    assert error<3e-5
    q=dict(teacher=teacher,router_model=book["model"],preserved_release_sha=audit["manifest"],
           router_predictions_sha=sha(P5A/"frozen-predictions.json"),max_cpu_single_delta_hp=error,
           thresholds=r.threshold,fixtures=receipts,arms=ARMS,benchmark_roots_per_encounter=BENCH_PER_ENCOUNTER)
    f=OUT/"policy-lock.json"
    if f.exists():
        assert digest(read(f))==digest(q)
    else:
        save(f,q)
    print("5B restored 84 frozen 5A choices per router; max single-score difference",error,flush=True)
    return q


def start():
    global LIVE,PLAN,ROUTER
    PLAN=read(OUT/"policy-lock.json")
    runtime.RAW=runtime.accepted.RAW=RAW
    LIVE=runtime.Runtime(PLAN["teacher"])
    ROUTER=Router(get(PLAN["router_model"])["Hard"])
    p.torch.set_num_threads(1)
    Finalize(None,LIVE.close,exitpriority=20)


def no_search(_):
    raise AssertionError("unexpected evaluator query during opening restoration")


def capture(e):
    tick=perf_counter_ns()
    if "conditional" not in LIVE.natives:
        LIVE.natives["conditional"]=Native(ASSET/PLAN["teacher"]["conditional"]["path"],True)
    n=LIVE.natives["conditional"]
    job=dict(e["job"],open=True,search=False,one_step=True,audit_root_public=True,audit_log=False,transition_limit=96)
    w,_,_=n.run(job,no_search,LIVE.outside,Counter())
    q=w["audit_root_public"]
    assert not w["search_log"] and q["board"]["hp"]==e["hp"] and q["deck"]==e["deck"]
    return q,perf_counter_ns()-tick


def restore(e):
    q,elapsed=capture(e)
    b=q["board"]
    allowed=b["phase"]=="PlayerPlayPhase" or (b["phase"]=="PlayerTurnStart" and
              (b["choice"] or {}).get("kind")=="DiscardFromHandAndDraw" and bool(b["hand"]))
    assert allowed and b["round"]==1 and q["menu"] and not b["terminal"]
    return q,elapsed


def world_key(rows):
    return digest([r["id"] for r in rows])


def route_shard(task):
    number,entries=task
    path=RAW/"routing"/f"{number:04}.json.gz"
    key=world_key(entries)
    if path.is_file():
        q=read(path)
        assert q["key"]==key
        return pin(path),q["summary"]
    records=[]
    errors=[]
    for e in entries:
        try:
            before=perf_counter()
            q,ns=restore(e)
            r=ROUTER.choose(q,e["encounter"],e["room"])
            choices=FIXED|{k:v["teacher"] for k,v in r.items()}
            records.append(dict(id=e["id"],seed=e["seed"],encounter=e["encounter"],room=e["room"],public=q,
                                hash=native_digest(q),choices=choices,detail=r,open_ns=ns,elapsed=perf_counter()-before))
        except Exception:
            errors.append(dict(id=e["id"],seed=e["seed"],error=traceback.format_exc()))
    summary=dict(attempted=len(entries),routed=len(records),failed=errors)
    save(path,dict(key=key,rows=records,summary=summary))
    return pin(path),summary


def score_teacher(e,name,opening,audit=True):
    global LAST
    cold=name not in LIVE.policies
    start=perf_counter_ns()
    LIVE.scorer(name)
    cache_ns=perf_counter_ns()-start
    switched=LAST is not None and LAST!=name
    LAST=name
    job=dict(e["job"],audit_root_public=bool(audit))
    w,menus,cost=LIVE.play(job,name,"conditional" if audit else "reference")
    if audit:
        assert native_digest(w["audit_root_public"])==opening["hash"]
    timing=dict(cost,resolve_ns=cache_ns,weight_first_loads=int(cold),weight_load_ns=cache_ns if cold else 0,
                resident_switches=int(switched),resident_switch_ns=cache_ns if switched and not cold else 0)
    row=dict(status=w["status"],timing=timing,steps=w["steps"],hash=w["hash"],verified=False)
    if w.get("unsupported"):
        return dict(row,status="UnsupportedActions",reported_status=w["status"],failure=dict(tape=w["tape"],unsupported=w["unsupported"]))
    if w["status"] not in runtime.accepted.SETTLED or len(w["settled"])!=1:
        return dict(row,failure=dict(tape=w["tape"],menus=w["search_log"][-8:]))
    f=runtime.accepted.deployed(w)
    assert f["enc"]==e["encounter"] and f["room"]==e["room"] and f["entry"]==e["hp"] and f["before"]==e["before"]
    assert [w["cards"][i] for i in f["deck"]]==e["deck"]
    if not audit:
        return dict(row,fight=f,signature=native_digest(f))
    streak=best=0
    wins=0
    deferrals=[]
    scores=iter(menus)
    for m in w["search_log"]:
        if "chosen" not in m and "score_only" not in m:
            streak=0
            continue
        _,_,values=next(scores)
        if "chosen" not in m:
            streak=0
            continue
        limits=[c["end"]["hp"] for c in m["options"] if c["end"].get("terminal") and c["end"]["hp"]>0]
        wins+=bool(limits)
        if limits and not m["options"][m["chosen"]]["end"].get("terminal"):
            streak+=1
            best=max(best,streak)
            deferrals.append([m["step"],max(limits),values[m["chosen"]]])
        else:
            streak=0
    assert next(scores,None) is None
    _,_,stall,repeat=physical_evidence(f)
    return dict(row,fight=f,signature=native_digest(f),queries=len(w["search_log"]),deploy=sum("chosen" in m for m in w["search_log"]),
                transitions=sum(m["stats"]["steps"] for m in w["search_log"]),opportunities=wins,deferrals=deferrals,
                maximum_streak=best,max_no_hp=stall,max_identical_public=repeat)


def prove(records):
    work=[(e,r) for e,r in records if "fight" in r]
    jobs=[dict(e["job"],open=True,search=False,force=[a[1] for a in r["fight"]["actions"]]) for e,r in work]
    native=ASSET/PLAN["teacher"]["physical"]["path"]
    t=perf_counter()
    try:
        results=p.sim(jobs,native) if jobs else []
    except (RuntimeError,OSError) as err:
        results=[]
        for j in jobs:
            try:
                one,=p.sim([j],native)
            except (RuntimeError,OSError) as e:
                one=dict(error=str(e),initial_batch_error=str(err))
            results.append(one)
    for (_,r),w in zip(work,results,strict=True):
        r["proof"]=dict(hash=w.get("hash"),status=w.get("status"),settled=w.get("settled"),error=w.get("error"))
        r["verified"]=w.get("hash")==r["hash"] and w.get("settled")==[r["fight"]]
    return perf_counter()-t


def battle_shard(task):
    number,entries,route_ref=task
    path=RAW/"battles"/f"{number:04}.json.gz"
    key=digest([world_key(entries),route_ref])
    if path.is_file():
        result=read(path)
        assert result["key"]==key
        return pin(path),result["summary"]
    tick=perf_counter()
    by_id={r["id"]:r for r in get(route_ref)["rows"]}
    data=[]
    pending=[]
    for e in entries:
        r=by_id.get(e["id"])
        out={}
        if r:
            ordered=sorted(set(r["choices"].values()),key=lambda m:digest(["5b-teacher-order",e["id"],m]))
            for name in ordered:
                try:
                    row=score_teacher(e,name,r)
                except Exception:
                    row=dict(status="native_exception",verified=False,error=traceback.format_exc())
                    LIVE.reset()
                pending.append((e,row))
                out[name]=row
        data.append(dict(id=e["id"],seed=e["seed"],room=e["room"],encounter=e["encounter"],hp=e["hp"],
                         choices=r["choices"] if r else {},results=out))
    proof_s=prove(pending)
    stats=Counter(r["status"] if r["verified"] else "unverified:"+r["status"] for _,r in pending)
    summary=dict(roots=len(data),actual=len(pending),verified=sum(r["verified"] for _,r in pending),
                 full=sum(bool(r["results"]) and all(z["verified"] for z in r["results"].values()) for r in data),
                 statuses=stats,proof_s=proof_s,elapsed=perf_counter()-tick)
    save(path,dict(key=key,route=route_ref,rows=data,summary=summary))
    return pin(path),summary


def benchmark_shard(task):
    arm,entries=task
    t=perf_counter()
    rows=[]
    for e in entries:
        if arm in FIXED:
            name=FIXED[arm]
            open_ns=feature_ns=route_ns=0
        else:
            pub,open_ns=restore(e)
            choice=ROUTER.choose_one(pub,e["encounter"],e["room"],arm)
            name=choice["teacher"]
            feature_ns=choice["feature_ns"]
            route_ns=choice["route_ns"]
        q=score_teacher(e,name,None,audit=False)
        rows.append(dict(id=e["id"],teacher=name,status=q["status"],signature=q.get("signature"),hash=q["hash"],
                         opening_ns=open_ns,feature_ns=feature_ns,route_ns=route_ns,timing=q["timing"]))
    return dict(rows=rows,worker_s=perf_counter()-t)


def split(entries):
    return [(i//CHUNK,entries[i:i+CHUNK]) for i in range(0,len(entries),CHUNK)]


def probe():
    """Recheck the frozen runtime on already opened development fixtures."""
    lock()
    start()
    roots=read(P2B/"root-plan.json")["roots"]
    known=read(P2B/"public-gate.json")["roots"]
    data=[]
    try:
        for room in ("Elite","Boss"):
            e=next(r for r in roots if r["room"]==room)
            q,_=restore(e)
            assert q==known[e["id"]],e["id"]
            opened=dict(hash=native_digest(q))
            runs=[(e,score_teacher(e,m,opened)) for m in NAMES]
            prove(runs)
            assert all(r["verified"] for _,r in runs)
            for name,(_,r) in zip(NAMES,runs,strict=True):
                again=score_teacher(e,name,None,audit=False)
                assert again["hash"]==r["hash"] and again["signature"]==r["signature"]
            data.append(dict(id=e["id"],room=room,public_sha=opened["hash"],teachers={k:r for k,(_,r) in zip(NAMES,runs,strict=True)}))
    finally:
        LIVE.close()
    dest=RAW/"engineering-probe.json.gz"
    save(dest,data)
    save(OUT/"engineering-probe.json",dict(file=pin(dest),entrances=len(data),native_exact=len(data)*len(NAMES)))
    print("5B known-root probe: 10 score/play/independent-replay witnesses",flush=True)


def inspect_openings():
    index=read(OUT/"battle-index.json")
    entries=get(index["roster"])
    wanted={r["id"] for r in index["failed_route"]}
    start()
    records=[]
    try:
        for e in entries:
            if e["id"] not in wanted:
                continue
            q,ns=capture(e)
            b=q["board"]
            row=dict(id=e["id"],position=e["position"],room=e["room"],encounter=e["encounter"],
                     phase=b["phase"],round=b["round"],turn=b["turn"],choice=b["choice"],
                     hand=len(b["hand"]), menu=q["menu"], terminal=b["terminal"],masked=q["masked"])
            records.append(row)
            print(row,flush=True)
    finally:
        LIVE.close()
    save(OUT/"opening-exclusions.json",records)


def benchmark_start(entry,barrier):
    start()
    for name in NAMES:
        LIVE.scorer(name)
    q,_=restore(entry)
    ROUTER.choose(q,entry["encounter"],entry["room"])
    for name in NAMES:
        assert "fight" in score_teacher(entry,name,None,audit=False)
    save(barrier/f"{os.getpid()}.json",dict(pid=os.getpid(),time=time(),models=list(NAMES)))


def benchmark_passes(pool,entries,outcomes,finished,record,folder="benchmark"):
    count=12*BENCH_PER_ENCOUNTER
    by_id={x["id"]:x for f in outcomes[:int(np.ceil(count/CHUNK))] for x in get(f)["rows"]}
    tests=entries[:count]
    if len(tests)!=count or any(e["id"] not in by_id or not by_id[e["id"]]["results"] or
                               not all(x["verified"] for x in by_id[e["id"]]["results"].values()) for e in tests):
        print("5B benchmark would lack a verified predeclared fixture",flush=True)
        return
    blocks=[part for _,part in split(tests)]
    measured={(b["pass_id"],b["arm"]) for b in finished}
    for turn,order in enumerate((ARMS,ARMS[::-1])):
        for arm in order:
            if time()+80>=cutoff("run"):
                break
            if (turn,arm) in measured:
                continue
            begin=perf_counter()
            chunks=list(pool.map(benchmark_shard,[(arm,b) for b in blocks]))
            wall=perf_counter()-begin
            measurements=[r for c in chunks for r in c["rows"]]
            faults=[]
            for r in measurements:
                original=by_id[r["id"]]
                n=original["choices"][arm]
                q=original["results"][n]
                if r["teacher"]!=n or r["signature"]!=q["signature"] or r["hash"]!=q["hash"]:
                    faults.append(r["id"])
            dest=RAW/folder/f"{turn}-{arm}.json.gz"
            save(dest,dict(arm=arm,pass_id=turn,rows=measurements,faults=faults,wall=wall))
            finished.append(dict(arm=arm,pass_id=turn,wall=wall,count=len(measurements),faults=faults,file=pin(dest)))
            record()
            print("5B single-policy timing",turn,arm,len(measurements),round(wall,2),"s",flush=True)


def benchmark_existing():
    path=OUT/"battle-index.json"
    index=read(path)
    entries=get(index["roster"])
    assert time()+200<cutoff("run")
    existing=index.get("benchmarks",[])
    if existing and not index.get("warm_barrier"):
        index["benchmark_pre_barrier"]=existing
        index["benchmarks"]=[]
    barrier=RAW/"benchmark-warm"/str(time_ns())
    barrier.mkdir(parents=True)
    with ProcessPoolExecutor(WORKERS,initializer=benchmark_start,initargs=(entries[0],barrier)) as pool:
        wake=[pool.submit(int,0) for _ in range(WORKERS)]
        end=min(time()+120,cutoff("run")-120)
        while len(list(barrier.glob("*.json")))<WORKERS:
            if any(f.done() and f.exception() is not None for f in wake):
                for f in wake:
                    f.result()
            assert time()<end,"benchmark workers did not finish individual warmups"
            sleep(.25)
        for f in wake:
            f.result()
        index["warm_barrier"]=dict(workers=WORKERS,entries=[pin(p) for p in sorted(barrier.glob("*.json"))])
        save(path,index)
        benchmark_passes(pool,entries,index["unique"],index["benchmarks"],lambda:save(path,index),"benchmark-warmed")


def run():
    lock()
    source=read(OUT/"entrance-plan.json")
    entries=get(source["roster"])
    assert len(entries)==source["count"] and world_key(entries)==source["id_order_sha"]
    assert entries and len(entries)==len({r["seed"] for r in entries})
    shards=split(entries)
    choices=[]
    outcomes=[]
    broken=[]
    routed=0
    totals=Counter()
    bench=[]
    route_elapsed=0.
    battle_elapsed=0.
    def record():
        save(OUT/"battle-index.json",dict(roster=source["roster"],routing=choices,failed_route=broken,unique=outcomes,
             planned=len(entries),routed=routed,totals=totals,benchmarks=bench,route_elapsed=route_elapsed,battle_elapsed=battle_elapsed,
             workers=WORKERS,chunk=CHUNK))
    with ProcessPoolExecutor(WORKERS,initializer=start) as pool:
        t=perf_counter()
        for lo in range(0,len(shards),2*WORKERS):
            if time()+150>=cutoff("run"):
                break
            for ref,q in pool.map(route_shard,shards[lo:lo+2*WORKERS]):
                choices.append(ref)
                routed+=q["routed"]
                broken.extend(q["failed"])
            route_elapsed=perf_counter()-t
            record()
        print("5B locked",routed,"public choices before main battle execution",flush=True)
        t=perf_counter()
        inputs=[(number,rows,r) for (number,rows),r in zip(shards[:len(choices)],choices,strict=True)]
        for lo in range(0,len(inputs),2*WORKERS):
            if time()+95>=cutoff("run"):
                break
            for ref,q in pool.map(battle_shard,inputs[lo:lo+2*WORKERS]):
                outcomes.append(ref)
                totals.update({k:q[k] for k in ("roots","actual","verified","full")})
                totals["proof_s"]+=q["proof_s"]
                totals.update(q["statuses"])
            battle_elapsed=perf_counter()-t
            record()
            print("5B independent outcomes",totals["full"],"/",len(entries),"roots",totals["verified"],"actual proofs",flush=True)
        if time()+220<cutoff("run"):
            benchmark_passes(pool,entries,outcomes,bench,record)
    record()


if __name__=="__main__":
    arg=sys.argv[1:]
    if arg==["--probe"]:
        probe()
    elif arg==["--inspect-openings"]:
        inspect_openings()
    elif arg==["--benchmark"]:
        benchmark_existing()
    else:
        run()
