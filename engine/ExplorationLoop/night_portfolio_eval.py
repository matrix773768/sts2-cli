"""Independently replay real single-network O96 developer battles."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter,time
import traceback

import loop1_eval
import night_portfolio_runtime as runtime
from night_portfolio_paths import ASSET, JB, OUT, RAW, checked, cutoff, digest, pin, read, save
from pipeline import Lane, digest as native_digest, p

LANES=12
CHUNK=4
CURRENT=None


def start():
    runtime.start()
    p.torch.set_num_threads(1)


def load(ref):
    global CURRENT
    if CURRENT==ref:
        return
    lane=Lane("O96","compact")
    path,_=checked(ref)
    state=p.torch.load(path,map_location="cpu",weights_only=False)
    lane.sc.model.load_state_dict(state["model"],strict=True)
    assert sum(t.numel() for t in lane.sc.model.parameters())==154673
    runtime.LIVE.policies["student"]=lane
    CURRENT=ref


def result_path(kind,arm,dose):
    return OUT/f"battle-{kind}-{arm}-{dose:02}.json"


def shard(task):
    kind,arm,dose,panel,block,weight,entries=task
    path=RAW/"3c"/"evaluation"/kind/arm/f"{dose:02}"/panel/f"{block:04}.json.gz"
    key=digest([(e["job"]["seed"],e["job"]["prefix"]) for e in entries])
    if path.exists():
        q=read(path)
        assert q["weight"]==weight and q["key"]==key
        return pin(path),q["summary"]
    load(weight)
    rt=runtime.LIVE
    t=perf_counter()
    data=[]
    checks=[]
    for e in entries:
        job=e["job"]
        w,scored,timing=rt.play(job,"student","reference")
        base=dict(seed=job["seed"],offset=len(job["prefix"]),status=w["status"],verified=False,
                  hp=None,steps=w["steps"],timing=timing)
        if w["status"] not in runtime.accepted.SETTLED or len(w["settled"])!=1:
            base["failure_detail"]=dict(tape=w["tape"],menus=w["search_log"][-6:])
            data.append(base)
            continue
        f=runtime.accepted.deployed(w)
        actions=[a[1] for a in f["actions"]]
        log=w["search_log"]
        search=dict(queries=len(log),scored=len(scored),candidates=sum(x["count"] for x in log),
                    deploy=sum("chosen" in x for x in log),steps=sum(x["stats"]["steps"] for x in log))
        sol=iter(scored)
        delay=[]
        streak=longest=0
        opportunities=0
        for m in log:
            if "chosen" not in m and "score_only" not in m:
                streak=0
                continue
            _,_,value=next(sol)
            if "chosen" not in m:
                streak=0
                continue
            wins=[o["end"]["hp"] for o in m["options"] if o["end"].get("terminal") and o["end"]["hp"]>0]
            opportunities+=bool(wins)
            if wins and not m["options"][m["chosen"]]["end"].get("terminal"):
                streak+=1
                longest=max(longest,streak)
                delay.append([m["step"],max(wins),value[m["chosen"]]])
            else:
                streak=0
        assert next(sol,None) is None
        checks.append(dict(job,open=True,search=False,force=actions))
        data.append(dict(base,entry=f["entry"],room=f["room"],fight=f,actions=actions,
                         search=search,hash=w["hash"],opportunities=opportunities,
                         deferrals=delay,maximum_streak=longest))
    proving=perf_counter()
    try:
        other=p.sim(checks,ASSET/rt.plan["physical"]["path"]) if checks else []
        for row,w in zip((q for q in data if "fight" in q),other,strict=True):
            if len(w["settled"])==1:
                proof=w["settled"][0]
                row["proof"]=dict(sha256=native_digest(proof),expected_hash=w["hash"])
                if proof==row["fight"] and w["hash"]==row["hash"]:
                    row.update(verified=True,hp=proof["hp"],win=proof["win"],potions=proof["potions"])
    except Exception:
        proof_failure=traceback.format_exc()
    else:
        proof_failure=None
    summary=dict(attempted=len(data),verified=sum(r["verified"] for r in data),
                 proof_s=perf_counter()-proving,worker_s=perf_counter()-t,proof_failure=proof_failure)
    save(path,dict(key=key,weight=weight,rows=data,summary=summary))
    return pin(path),summary


def run_panel(pool,kind,q,name,entries,base):
    tick=perf_counter()
    refs=[]
    failed=[]
    for lo in range(0,len(entries),CHUNK*LANES):
        if time()+85>=cutoff("evaluation"):
            break
        indices=range(lo,min(lo+CHUNK*LANES,len(entries)),CHUNK)
        payload=[(kind,q["arm"],q["dose"],name,i//CHUNK,q["weight"],entries[i:i+CHUNK]) for i in indices]
        for ref,s in pool.map(shard,payload):
            refs.append(ref)
            if s["attempted"]!=s["verified"]:
                failed.append(ref)
        if failed:
            break
    records=[r for ref in refs for r in read(checked(ref)[0])["rows"]]
    verified=[r for r in records if r["verified"]]
    met=loop1_eval.partitions(verified,base,name) if verified else {}
    for section in met.values():
        section["coverage_scope"]="complete developer panel" if len(verified)==len(entries) else "partial verified developer subset"
    clock=Counter()
    for r in records:
        clock.update(r["timing"])
    return dict(expected=len(entries),verified=len(verified),files=refs,failed=failed,summary=met,
                elapsed=perf_counter()-tick,actions_max=max((r["steps"] for r in records),default=0),
                max_deferral_streak=max((r.get("maximum_streak",0) for r in records),default=0),
                status=Counter(r["status"] for r in records),timing=dict(clock),
                opportunities=sum(r.get("opportunities",0) for r in records),
                deferrals=sum(len(r.get("deferrals",[])) for r in records))


def evaluate(pool,kind,point,panels,screen):
    path=result_path(kind,point["arm"],point["dose"])
    if path.exists():
        artifact=read(path)
        assert artifact["policy"]["weight"]==point["weight"]
        return artifact
    out={}
    for name in ("Hard","Natural"):
        entries,base=panels[name]
        if kind=="screen":
            entries=screen[name]
        outcome=run_panel(pool,kind,point,name,entries,base)
        out[name]=outcome
        if outcome["failed"]:
            break
    record=dict(policy={k:point[k] for k in ("arm","dose","weight")},panels=out)
    save(path,record)
    return record


def passed(z):
    groups=z["panels"]
    return all(k in groups and groups[k]["expected"]==groups[k]["verified"] and not groups[k]["failed"]
               for k in ("Hard","Natural"))


def choose_best(out):
    outcomes=[r for r in out if passed(r) and loop1_eval.eligible(r)]
    outcomes=[r for r in outcomes if r["panels"]["Hard"]["summary"]["Hard"]["gain"]>0.]
    if not outcomes:
        return None
    return max(outcomes,key=lambda p:(p["panels"]["Hard"]["summary"]["Hard"]["gain"],
                              p["panels"]["Natural"]["summary"]["Natural"]["gain"],-p["policy"]["dose"]))


def matched(final,arms):
    combo=next((k for k in arms if k not in ("J","B")),None)
    if combo is None:
        return {}
    results={}
    for role in ("latest","best"):
        x=final.get((combo,role))
        if not isinstance(x,dict) or not passed(x):
            continue
        for baseline in ("J","B"):
            y=final.get((baseline,role))
            if not isinstance(y,dict) or not passed(y):
                continue
            groups={}
            for panel in ("Hard","Natural"):
                left=[r for f in x["panels"][panel]["files"] for r in read(checked(f)[0])["rows"]]
                right={loop1_eval.key(r):r for f in y["panels"][panel]["files"]
                       for r in read(checked(f)[0])["rows"]}
                assert len(left)==len(right)
                groups[panel]=loop1_eval.partitions(left,right,panel)
            results[f"{combo}-{baseline}-{role}"]=dict(dose=[x["policy"]["dose"],y["policy"]["dose"]],panels=groups)
    return results


def run():
    fit=read(OUT/"fit-index.json")
    arms=fit["arms"]
    if not arms:
        return
    loop1_eval.OUT=OUT
    panels,screen=loop1_eval.panel_plan()
    screen_results={k:[] for k in arms}
    blocked={}
    final={}
    points={}
    main=OUT/"battle-evaluation.json"
    with ProcessPoolExecutor(LANES,initializer=start) as pool:
        for dose in sorted({item["dose"] for seq in arms.values() for item in seq}):
            for arm,seq in arms.items():
                row=next((p for p in seq if p["dose"]==dose),None)
                if row is None or arm in blocked or time()+180>=cutoff("evaluation"):
                    continue
                q=evaluate(pool,"screen",row,panels,screen)
                screen_results[arm].append(q)
                if any(v["failed"] for v in q["panels"].values()):
                    blocked[arm]="unverified or non-settling natural evaluation"
                elif passed(q) and loop1_eval.safety(q):
                    blocked[arm]=loop1_eval.safety(q)
                print("3C screening",arm,dose,passed(q),flush=True)
                save(main,dict(screen=screen_results,blocked=blocked,final=final,points=points))
        for arm,seq in arms.items():
            best=choose_best(screen_results[arm])
            latest=seq[-1] if seq else None
            points[arm]=dict(best=best["policy"]["dose"] if best else 0,
                             latest=latest["dose"] if latest else None)
        save(main,dict(screen=screen_results,blocked=blocked,final=final,points=points))
        for role in ("latest","best"):
            for arm,z in points.items():
                dose=z[role]
                if arm in blocked or dose is None or time()+180>=cutoff("evaluation"):
                    continue
                if dose==0:
                    final[arm,role]="frozen J-B historical verified ledger"
                else:
                    row=next(p for p in arms[arm] if p["dose"]==dose)
                    q=evaluate(pool,"full",row,panels,screen)
                    final[arm,role]=q
                    if any(v["failed"] for v in q["panels"].values()):
                        blocked[arm]="unverified or non-settling final evaluation"
                print("3C full",arm,role,dose,flush=True)
                save(main,dict(screen=screen_results,blocked=blocked,points=points,
                               final={a+"-"+r:v for (a,r),v in final.items()}))
    direct=matched(final,arms) if time()+75<cutoff("evaluation") else {}
    save(main,dict(screen=screen_results,blocked=blocked,points=points,
                   final={a+"-"+r:v for (a,r),v in final.items()},direct=direct))


if __name__=="__main__":
    run()
