"""Native source and standardized labels for four independently keyed panels."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from statistics import fmean
from time import perf_counter,time
from traceback import format_exc

from bv_paths import ARM, DOMAINS, DOSES, OUT, RAW, deadline, isolation, native_lab, open_pin, pin, read, save, sha
from labels20 import chosen_query, next_upgrade
from runtime20 import natural
from sources20 import options, order

LAB=None
WAVE=32


def init():
    global LAB
    LAB=native_lab()
    Finalize(None,LAB.close,exitpriority=20)


def stage(seed):
    rank=int.from_bytes(order("stage20-1",seed)[:2],"little")%100
    return "initial" if rank<4 else "early" if rank<35 else "middle" if rank<70 else "late"


def select_row(world,seed):
    stages={"initial":(0,0),"early":(2,5),"middle":(6,9),"late":(11,15)}
    requested=stage(seed)
    lo,hi=stages[requested]
    rows=[r for r in world["rows"] if r["pre"]["phase"]=="MapChoice" and
          r["menu"][r["action"]].startswith("Move {")]
    preferred=[r for r in rows if lo<=r["pre"]["floor"]<=hi]
    if preferred:
        r=min(preferred,key=lambda r:order("floor",seed,r["step"]))
    elif rows:
        r=min(rows,key=lambda r:(abs(r["pre"]["floor"]-lo),order("fallback",seed,r["step"])))
    else:
        return requested,None
    return requested,r


def src(job):
    role,seed=job
    evidence=RAW/"source"/role/f"{seed}.json.gz"
    ledger=RAW/"source-receipts"/role/f"{seed}.json.gz"
    if ledger.exists():
        return read(ledger)
    try:
        if evidence.exists():
            packet=read(evidence)
        else:
            packet=natural(LAB,seed)
            save(evidence,packet)
        w=packet["world"]
        wanted,r=select_row(w,seed)
        build=None
        if r is not None:
            prefix=w["tape"][:r["step"]]
            inspected=LAB.inspect(seed,prefix)
            assert "pool" in inspected,inspected
            build=dict(prefix=prefix,public=inspected["source"],query_pool=inspected["pool"],
                       encounters=chosen_query(inspected,f"{role}/{seed}",0),wanted=wanted)
        choices=[]
        for row in w["rows"]:
            opt=options(row)
            if opt is not None:
                choices.append(dict(step=row["step"],kind=opt["kind"],menu=opt["menu"],actions=opt["actions"]))
        result=dict(seed=seed,role=role,source=pin(evidence),status=packet["status"],build=build,options=choices,
                    deployment_s=packet["seconds"],proof_s=packet["proof_s"])
        save(ledger,result)
        return result
    except Exception:
        error=dict(seed=seed,role=role,status="EngineeringFailure",error=format_exc())
        save(ledger.with_suffix(".failure.json"),error)
        try:
            LAB.reset()
        except OSError:
            pass
        return error


def source_rows(role,count,start=0):
    base,bound=DOMAINS[role]
    assert 0<=start<start+count<=bound
    return [(role,k) for k in range(base+start,base+start+count)]


def sources(role,count,workers,start=0):
    begin=perf_counter()
    records=[]
    with ProcessPoolExecutor(workers,initializer=init) as pool:
        jobs=source_rows(role,count,start)
        for i in range(0,len(jobs),WAVE):
            next_batch=list(pool.map(src,jobs[i:i+WAVE]))
            records.extend(next_batch)
            summary=Counter(r["status"] for r in records)
            save(OUT/f"sources-{role}-{start}.json.gz",
                 dict(role=role,count=count,start=start,rows=records,status=summary,wall_s=perf_counter()-begin))
            print("sources",role,len(records),len(jobs),summary,flush=True)
            if any("error" in r for r in next_batch) or time()>deadline("distribution"):
                break
    return records


def freeze_natural(role,records):
    accepted=[r for r in records if r.get("build") is not None]
    eligible=[r for r in accepted if r["build"]["public"]["hp"]<r["build"]["public"]["max"]]
    strata=("ordinary","elite","boss")
    dose=DOSES[role]
    cap=round(len(accepted)/3) if role=="train" else round(len(accepted)*.375)
    bands=((0,.35),(.35,.6),(.6,.8),(.8,1))
    available=[]
    for lo,hi in bands:
        b=[r for r in eligible if lo<=r["build"]["public"]["hp"]/r["build"]["public"]["max"]<hi]
        available.append(sorted(b,key=lambda r:order("hp-stratum",role,r["seed"])))
    low=[]
    while len(low)<cap and any(available):
        for b in available:
            if b and len(low)<cap:
                low.append(b.pop()["seed"])
    selected=set(low)
    result=[]
    for rec in accepted:
        seed=rec["seed"]
        build=rec["build"]
        identity=f"{role}/{seed}"
        modes=["full","actual"] if seed in selected else ["full"]
        queries=[dict(room=k,enc=build["encounters"][k],mode=m,
                   keys=[condition(role,seed,i) for i in range(dose)]) for k in strata for m in modes]
        result.append(dict(seed=seed,identity=identity,group=identity,kind="natural",views=[dict(build,queries=queries)],
                      source=rec["source"],source_status=rec["status"]))
    return result


def condition(role,seed,i):
    return int.from_bytes(order("rep20-outer-1-keys-v1",role,seed,i)[:8],"big")


def run_world(item):
    role,entry=item
    seed=entry["seed"]
    key_id=entry["identity"].split("/")[-1]
    result=RAW/"labels"/role/f"{key_id}.json.gz"
    if result.exists():
        previous=read(result)
        assert previous["identity"]==entry["identity"] and previous["assignment"]==sha_of(entry)
        return dict(previous["record"],file=pin(result))
    rows=[]
    evidence=[]
    begin=perf_counter()
    fail=None
    try:
        for view_idx,view in enumerate(entry["views"]):
            for query in view["queries"]:
                for i,k in enumerate(query["keys"]):
                    request=dict(prefix=view["prefix"],enc=query["enc"],hp=query["mode"],key=k)
                    lab=LAB.battle(seed,request,ARM)
                    rows.append(dict(view=view_idx,room=query["room"],enc=query["enc"],mode=query["mode"],i=i,key=k,
                         status=lab["status"],verified=lab["verified"],seconds=lab.get("seconds"),proof_s=lab.get("proof_s"),
                         short=lab.get("short_verified",0),longest=lab.get("longest",0),invalid=lab.get("invalid",0),
                         **(dict(z=int(not lab["win"]),y=lab["hp"],h=lab["entry"]["entry_hp"],
                            max_hp_end=lab["after"]["max"],pots=lab["fight"]["potions"]) if lab["verified"] else {})))
                    evidence.append(lab)
    except Exception:
        fail=format_exc()
    if fail is not None:
        failed=result.with_suffix(".failure.json.gz")
        save(failed,dict(seed=seed,error=fail,identity=entry["identity"],partial=rows,evidence=evidence))
        return dict(seed=seed,status="EngineeringFailure",error=fail,file=pin(failed))
    record=dict(seed=seed,identity=entry["identity"],status="complete",results=rows,wall_s=perf_counter()-begin)
    save(result,dict(identity=entry["identity"],assignment=sha_of(entry),record=record,evidence=evidence))
    return dict(record,file=pin(result))


def sha_of(obj):
    from hashlib import sha256
    import json
    return sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def collect(role,entries,workers,tag):
    enter=perf_counter()
    receipts=[]
    with ProcessPoolExecutor(workers,initializer=init) as pool:
        for i in range(0,len(entries),WAVE):
            batch=list(pool.map(run_world,[(role,x) for x in entries[i:i+WAVE]]))
            receipts.extend(batch)
            counts=Counter(x["status"] for r in receipts for x in r.get("results",()))
            verified=sum(x["verified"] for r in receipts for x in r.get("results",()))
            broken=[r for r in batch if r.get("error")]
            summary=dict(role=role,tag=tag,assigned=len(entries),received=len(receipts),
                         verified=verified,wall_s=perf_counter()-enter)
            result={"summary":summary,"receipts":receipts}
            if role not in {"confirm","marginal"}:
                summary["status"]=counts
            save(OUT/f"labels-{role}-{tag}.json.gz",result)
            print("labels",role,tag,len(receipts),len(entries),"verified",verified,flush=True)
            if broken or time()>deadline("distribution"):
                break
    return receipts


def pilot(workers):
    scope=isolation()
    save(OUT/"source-isolation.json",scope)
    sources_by_world=sources("train",256,workers)
    assert len(sources_by_world)==256 and not any("error" in row for row in sources_by_world)
    panel=freeze_natural("train",sources_by_world)
    path=OUT/"pilot-lock.json.gz"
    save(path,dict(scope="train-only",source=sha(OUT/"sources-train-0.json.gz"),rows=panel,
                   label_dose=DOSES["train"],pilot_seed_separation=True))
    data=collect("train",panel,workers,"pilot")
    assert len(data)==len(panel) and all("error" not in r for r in data)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("action",choices=("pilot","sources","labels"))
    cli.add_argument("--role",choices=DOMAINS,default="train")
    cli.add_argument("--count",type=int,default=256)
    cli.add_argument("--start",type=int,default=0)
    cli.add_argument("--workers",type=int,default=6)
    cli.add_argument("--tag",default="main")
    args=cli.parse_args()
    if args.action=="pilot":
        pilot(args.workers)
    elif args.action=="sources":
        sources(args.role,args.count,args.workers,args.start)
    else:
        path=OUT/f"plan-{args.role}.json.gz"
        collect(args.role,read(path)["rows"],args.workers,args.tag)
