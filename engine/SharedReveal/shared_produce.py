"""Generate paired labels on original physical roots. All label worlds are independently replayed."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from statistics import mean
from time import perf_counter,time
import traceback

from shared_paths import FORMAT, OUT, RAW, ROOMS, cutoff, open_pin, pin, read, save, sha
from shared_runtime import Runtime
from shared_source import materialize
from search_census import rank
from candidates import diversity
from estimate import get, verify
from runtime_audit import digest, parity
from pipeline import selected

WORKER=None
N=8


def start():
    global WORKER
    WORKER=Runtime()
    Finalize(None,WORKER.close,exitpriority=20)


def paired_seed(r,split,i):
    return int.from_bytes(rank("rep13-shared-value",r["id"],split,i)[:8],"little")&((1<<63)-1)


def based_action(ctx, which):
    row=next(x for x in ctx["actions"] if x["native"]==which)
    return dict(context=ctx, action=which, event=row["event"], kind=row["binding"]["kind"],
                card=row["binding"]["card"])


def candidates(root, m, w, entry, experiment_policy):
    ctx=m["s1_context"]; deck=entry["deck"]; tape=root["tape"]
    assert ctx["actor"]==m["actor"]==tape[0]
    opts, scores=m["options"],m["scores"]
    best=selected(scores,[a["end"] for a in opts])
    def d(i,category):
        return dict(id=f"D{i}", family="D96", category=category, path=opts[i]["actions"],
                    endpoint=opts[i]["end"], score=scores[i], index=i)
    f=dict(id="F",family="BASE",path=tape[:1],must_act=tape[0],**based_action(ctx,tape[0]))
    ds=[d(best,"best")]
    remaining=[i for i in range(len(opts)) if i!=best and opts[i]["actions"]!=opts[best]["actions"]]
    if remaining:
        near=min(remaining,key=lambda i:(abs(scores[best]-scores[i]),i))
        ds.append(d(near,"nearest"))
        remaining.remove(near)
    if remaining:
        varied=min(remaining,key=lambda i:(diversity(opts[best]["end"],opts[i]["end"]),i))
        ds.append(d(varied,"diverse"))
    routes=[f]+ds
    if not experiment_policy["random_examples"]:
        return routes
    sample_rank=int.from_bytes(rank("offline-routes",root["id"])[:2],"little")
    barriers=[b for b in m["prefixes"] if b.get("event") and
              b["binding"]["kind"] in {"card","potion","end_turn"}]
    for long, denom in ((False,3),(True,6)):
        if sample_rank%denom:
            continue
        choices=[b for b in barriers if bool(b["prefix"])==long and
                 b["prefix"]+[b["reveal_action"]] not in [z["path"] for z in routes]]
        if not choices:
            continue
        event=min(choices,key=lambda b:(b["binding"]["kind"]!="card",
                 rank("offline-reveal",root["id"],b["prefix"],b["reveal_action"])))
        prefix,action=event["prefix"],event["reveal_action"]
        earlier=ctx
        if long:
            q=dict(root["job"],prefix=root["job"]["prefix"]+prefix,one_step=True,s1_input=True)
            rw,_,_=WORKER.run(q)
            menus=rw["search_log"]
            if not menus or "s1_context" not in menus[0] or not menus[0]["s1_context"]:
                continue
            earlier=menus[0]["s1_context"]
            if action not in {a["native"] for a in earlier["actions"]}:
                continue
        facts=based_action(earlier,action)
        if long and not facts["event"]:
            facts["event"]=event["event"]
            facts["context"]={**earlier,"actions":[dict(s,event=event["event"]) if s["native"]==action else s
                                                    for s in earlier["actions"]]}
        routes.append(dict(id="DR" if long else "R",family="DR" if long else "R",
                           path=prefix+[action],**facts))
    return routes


def slice_labels(runtime,r,routes,public,split):
    items,checks=[],[]
    for i in range(N):
        seed=paired_seed(r,split,i)
        for route in routes:
            item,check=get(runtime,r,route,seed,public)
            items.append(dict(item,i=i))
            if check: checks.append(check)
    seconds=verify(runtime,items,checks)
    return items,seconds


def one(spec, split, path, settings):
    now=perf_counter()
    entry=materialize(spec["ref"],spec)
    q=entry["job"]
    natural,_,timing=WORKER.run(q)
    if len(natural["settled"])!=1:
        return dict(spec=spec, failure="unsettled",status=natural["status"])
    f,=natural["settled"]
    assert (f["entry"],f["before"],f["room"],f["enc"])==(entry["entry"],entry["before"],q["room"],q["enc"])
    assert [natural["cards"][n] for n in f["deck"]]==entry["deck"]
    tape=[a[1] for a in f["actions"]]
    log=natural["search_log"]
    eligible=[x for x in log if not x["has_reference"] and x["count"]>=2]
    if not eligible:
        return dict(spec=spec,failure="no B with at least two candidates",queries=len(log))
    chosen=min(eligible,key=lambda z:rank("shared-root",q["seed"],spec["offset"],z["step"]))
    step=chosen["step"]
    root=dict(id=f"{q['seed']}:{spec['offset']}:{step}",job=dict(q,prefix=q["prefix"]+tape[:step]),
              fallback=True,tape=tape[step:])
    world,_,restored=WORKER.run(dict(root["job"],audit_capture=True,one_step=True,audit_root_public=True,s1_input=True))
    m,=world["search_log"]
    parity(dict(m,step=step),chosen)
    public=world["audit_root_public"]
    assert m["s1_context"]["board"]==public["board"]
    routes=candidates(root,m,world,entry,settings)
    # All routes and scoring identities are sealed before computing the first conditional outcome.
    recipe=path.with_name(path.stem.removesuffix(".json")+".recipe.json.gz")
    doc=dict(root=root,entry=entry,public=public,menu=m,routes=routes,settings=settings)
    if recipe.exists():
        assert digest(read(recipe)["routes"])==digest(routes)
    else:
        save(recipe,doc)
    labels={}
    audit_s=0.
    for group in (("primary","holdout") if split=="dev" else ("primary",)):
        portion=path.with_name(path.stem.removesuffix(".json")+f".{group}.json.gz")
        if portion.exists(): data=read(portion)
        else:
            result,proof=slice_labels(WORKER,root,routes,public,group)
            data=dict(root=root["id"],rows=result,proof_s=proof,recipe=sha(recipe))
            save(portion,data)
        assert data["root"]==root["id"] and data["recipe"]==sha(recipe)
        labels[group]=data["rows"]
        audit_s+=data["proof_s"]
    mandatory={r["id"] for r in routes if r["id"]=="F" or r["family"]=="D96"}
    passed=all(a["verified"] for g in labels.values() for a in g if a["candidate"] in mandatory)
    return dict(root=root["id"],spec=spec,room=q["room"],enc=q["enc"],seed=q["seed"],split=split,
                recipe=pin(recipe),labels=labels,passed=passed,counts=dict(queries=len(log),eligible=len(eligible)),
                timing=dict(wall=perf_counter()-now,native=timing,root=restored,proof_s=audit_s))


def worker(spec, split, settings):
    path=RAW/"production"/split/f"{spec['seed']}-{spec['offset']}.json.gz"
    if path.exists(): x=read(path)
    else:
        try:
            x=one(spec,split,path,settings)
        except Exception:
            x=dict(spec=spec,failure=traceback.format_exc())
            WORKER.reset()
        save(path,x)
    rows=[a for g in x.get("labels",{}).values() for a in g]
    return dict(asset=pin(path),room=spec["room"],id=x.get("root"),failure=x.get("failure"),
                passed=x.get("passed",False),routes=len(rows),verified=sum(a["verified"] for a in rows),
                wall=x.get("timing",{}).get("wall",0.))


def run(stage, processes):
    settings=dict(schema=FORMAT,random_examples=True,main_split="J-B O96 F and full C",condition_draws=N)
    ready=read(OUT/"train-entrances.json")["rooms"]
    dev=read(OUT/"dev-entrances.json")["rooms"]
    assert not {x["seed"] for r in ROOMS for x in ready[r]} & {x["seed"] for r in ROOMS for x in dev[r]}
    source={"train":ready,"dev":dev}
    t=perf_counter()
    done=[]; used=Counter(); picked=Counter(); errors=Counter()
    if stage=="pilot":
        quotas={"train":12,"dev":6}
    else:
        plan=read(OUT/"allocation.json")
        assert plan["settings"]==settings
        quotas=plan["quotas"]
    stage_path=OUT/f"production-{stage}.json"
    def publish():
        info=dict(stage=stage,settings=settings,quotas=quotas,files=done,picked={s:{r:picked[s,r] for r in ROOMS} for s in source},
                  scanned={s:{r:used[s,r] for r in ROOMS} for s in source},
                  verified=sum(z["verified"] for z in done),routes=sum(z["routes"] for z in done),
                  wall=perf_counter()-t,errors=errors)
        save(stage_path,info)
        return info
    with ProcessPoolExecutor(processes,initializer=start) as pool:
        while time()+95 < cutoff("production_stop"):
            batch=[]
            for split in ("dev","train"):
                for room in ROOMS:
                    waiting=quotas[split]-picked[split,room]
                    start_at=used[split,room]
                    step=min(8 if split=="dev" else 16,max(0,waiting+3 if waiting>0 else 0))
                    pending=source[split][room][start_at:start_at+step]
                    used[split,room]+=len(pending)
                    batch.extend((split,pool.submit(worker,x,split,settings)) for x in pending)
            if not batch: break
            for split, job in batch:
                r=job.result()
                use=r["passed"] and picked[split,r["room"]]<quotas[split]
                picked[split,r["room"]]+=int(use)
                done.append(dict(r,selected=use,split=split))
                if r["failure"]:errors[r["failure"].strip().splitlines()[-1]]+=1
            res=publish()
            print(stage,res["picked"],res["routes"],res["verified"],round(res["wall"],2),flush=True)
    res=publish()
    if stage=="pilot":
        assert min(picked.values())>=5 and sum(picked.values())>=24 and res["verified"]>=.97*res["routes"]
        # Bounded reserves for model training and native battle evaluation remain outside production's cutoff.
        rate=sum(picked.values())/max(res["wall"],1.)
        capacity=int((cutoff("production_stop")-time()-120)*rate*.80)+sum(picked.values())
        dev_goal=min(128,max(32,int(capacity*.20)//2))
        train_goal=min(512,max(64,(capacity-2*dev_goal)//2))
        save(OUT/"allocation.json",dict(quotas=dict(train=train_goal,dev=dev_goal),
             pilot=sha(stage_path),capacity=capacity,settings=settings,rate=rate))


if __name__=="__main__":
    arg=ArgumentParser()
    arg.add_argument("stage",choices=("pilot","main"))
    arg.add_argument("--processes",type=int,default=10)
    x=arg.parse_args()
    run(x.stage,x.processes)
