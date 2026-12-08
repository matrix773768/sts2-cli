"""Audit previously verified first-act routing and the LOOP-2 terminal witness."""
from collections import Counter

from review_paths import EXT,LOOP,OUT,RAW,read,receipt,save,sha,verify_asset
from classic import JB,ROUTE,configure,models,scorer,verdict
from e_route import Adapter,routing
from native_eval import frozen_assets
from battle import force_replay
from pipeline import Native,digest,p
import pipeline


def compare_route_files(route):
    all_rows={}
    census={arm:Counter() for arm in ("A","B-Hard")}
    delays={}
    for pin in route["files"]:
        payload=read(verify_asset(pin))
        assert payload["summary"]["complete_pairs"]==len(payload["seeds"])
        for s in payload["seeds"]:
            key=str(s)
            assert s not in all_rows
            row=payload["rows"][key]
            worlds=payload["worlds"][key]
            z={}
            all_rows[s]=z
            for arm,counter in census.items():
                q=row[arm]
                n=worlds[arm]["native"]
                dispatch=worlds[arm]["dispatch"]
                assert all(d["teacher"]==("B40" if arm=="B-Hard" and d["room"] in ("Elite","Boss") else "J-B")
                           for d in dispatch)
                counter.update(assigned=1,verified=q["verified"],invalid=q["invalid"],
                               truncated=q["status"]=="Truncated",
                               other_terminal=q["status"] not in ("Boss1Clear","Death"),
                               max_streak=0,terminal_offers=n["opportunities"],deferred=len(n["deferrals"]),
                               affected_worlds=bool(n["deferrals"]),at_least_32=n["max_consecutive"]>=32,
                               unknown_dispatch=sum(d["calls"] for d in dispatch if d["unknown"]))
                counter["max_streak"]=max(counter["max_streak"],n["max_consecutive"])
                z[arm]=dict(status=q["status"],streak=n["max_consecutive"],deferred=len(n["deferrals"]),
                            longest_fight=n["longest_fight"])
    assert len(all_rows)==route["target"]==4096
    for s,z in all_rows.items():
        if max(v["streak"] for v in z.values())>=32:
            delays[s]=z
    novel={s:z for s,z in delays.items() if z["B-Hard"]["streak"]>=32>z["A"]["streak"]}
    challenge=census["B-Hard"]
    base=census["A"]
    cost=route["arms"]["B-Hard"]["seconds"]/route["arms"]["A"]["seconds"]-1
    guards=dict(total=len(all_rows)>=2048,positive_paired_lower=route["paired"]["clear"]["ci95"][0]>0,
         full_native=all(c["verified"]==len(all_rows) and not c["invalid"] for c in census.values()),
         system_termination=(challenge["other_terminal"]-base["other_terminal"]<2 and not novel),
         below_10pct_native_elapsed=cost<=.1)
    result=dict(source=sha(EXT/"act1-route-results.json"),arms={a:dict(v) for a,v in census.items()},
                gate=guards,new_streak_32=novel,streak_witnesses=delays,native_elapsed_change=cost,
                cost_scope="sum of actual per-world native search, scoring and transport; common formal waves have one joint wall clock")
    save(OUT/"first-act-guards.json",result)
    return result


def decline_trace(w,menus):
    decline=[]
    opportunities=0
    membership=iter(menus)
    streak=longest=0
    last=None
    for m in w["search_log"]:
        if "chosen" not in m and "score_only" not in m:
            streak=0
            continue
        opts,chosen,values=next(membership)
        assert opts==m["options"] and chosen==m.get("chosen",m.get("score_only"))
        winning=[i for i,o in enumerate(opts) if o["end"].get("terminal") and o["end"]["hp"]>0]
        if "chosen" not in m or not winning:
            streak=0
            continue
        opportunities+=1
        if opts[chosen]["end"].get("terminal"):
            streak=0
            continue
        best=max(winning,key=lambda i:opts[i]["end"]["hp"])
        e=opts[chosen]["end"]
        t=opts[best]["end"]
        entry=m.get("act1_entry",0)
        streak=streak+1 if entry==last else 1
        last=entry
        longest=max(streak,longest)
        decline.append(dict(step=m["step"],turn=m["turn"],room=m.get("act1_room"),
            fight_entry=entry,streak=streak,win_hp=t["hp"],chosen_hp=e["hp"],max_hp=e.get("max_hp"),
            enemy=[(x["kind"],x["hp"]) for x in e.get("enemies",[]) if x["hp"]>0],
            win_path=opts[best]["actions"],chosen_path=opts[chosen]["actions"],chosen_score=values[chosen],
            terminal_potions=t.get("potions"),chosen_potions=e.get("potions"),
            terminal_relics=t.get("relics"),chosen_relics=e.get("relics"),
            visible_heals=[x[0] for x in e.get("relics",[]) if x[0] in
                           ("BurningBlood","BlackBlood","BloodVial","MeatOnTheBone","EternalFeather")]))
    assert next(membership,None) is None
    return dict(opportunities=opportunities,declines=decline,longest=longest)


def witness_loop(nets):
    prior=read(LOOP/"failure-witness.json")["cases"][0]
    sample=read(verify_asset(prior["record"]))
    w=sample["result"]
    menus=[]
    for m in w["search_log"]:
        if "chosen" in m or "score_only" in m:
            menus.append((m["options"],m.get("chosen",m.get("score_only")),m["scores"]))
    initial=decline_trace(w,menus)
    assert len(initial["declines"])==prior["continuation_over_available_win"]
    pin=frozen_assets()
    out={}
    for name,budget in ((ROUTE,32),(ROUTE,96),(JB,96)):
        lane,score=scorer(*nets[name])
        worker=Native(verify_asset(pin["O96"]),True)
        try:
            job=dict(sample["entry"]["job"],open=True,search=True,witness=True,transition_limit=budget,detail=False)
            lane.clock=Counter()
            run,seen,_=worker.run(job,score,lane.outer,lane.clock)
            diagnostic=decline_trace(run,seen)
            ok=False
            result=dict(status=run["status"],steps=run["steps"],invalid=sum(z["stats"]["invalid"] for z in run["search_log"]))
            if len(run["settled"])==1:
                replay,=force_replay(p,verify_asset(pin["independent"]),[job],[run])
                ok=replay["hash"]==run["hash"] and replay["settled"]==run["settled"]
                result.update(verdict(run))
            record=RAW/"closing"/f"{name}-O{budget}-loop.json.gz"
            save(record,dict(run=run,diagnostic=diagnostic,verified=ok))
            out[f"{name}-O{budget}"]=dict(result,longest=diagnostic["longest"],
                declines=len(diagnostic["declines"]),verified=ok,raw=receipt(record))
        finally:
            worker.close()
            lane.close()
    return dict(historic=prior,recount=dict(longest=initial["longest"],declines=len(initial["declines"])),runs=out)


def witness_routes(audit):
    original=read(EXT/"act1-route-policy.json")
    original={**original,"challenger":"B40"}
    routing.RAW=RAW/"closing"/"routes"
    routing.RAW.mkdir(parents=True,exist_ok=True)
    pipeline.RAW=p.native.LOG=p.wire.LOG=routing.RAW
    routing.TEACHER_B="B40"
    captured={}
    class Observer(Native):
        def run(self,*args,**kwargs):
            data=super().run(*args,**kwargs)
            captured["data"]=data
            return data
    routing.Native=Observer
    pairs=audit["streak_witnesses"]
    order=sorted(pairs,key=lambda k:pairs[k]["B-Hard"]["streak"],reverse=True)
    cases=list(dict.fromkeys([*audit["new_streak_32"],*order[:3]]))[:8]
    session=Adapter(original)
    results={}
    try:
        for seed in cases:
            pair={}
            for arm in ("A","B-Hard"):
                done=session.play(seed,arm)
                world,menus,_=captured["data"]
                proof,=routing.p.tape_audit.verify([done["world"]],verify_asset(original["full_proof"]))
                diagnostic=decline_trace(world,menus)
                assert diagnostic["longest"]==done["native"]["max_consecutive"]
                assert diagnostic["longest"]==pairs[seed][arm]["streak"]
                file=routing.RAW/f"{seed}-{arm}.json.gz"
                save(file,dict(diagnostic=diagnostic,run=done,proof=proof,
                               fights=[dict(entry=f["entry_step"],enc=f["enc"],room=f["room"],end_hp=f["hp"],
                                   used_potions=f["potions"],actions=f["actions"],after=f["after"]) for f in world["settled"]]))
                pair[arm]=dict(longest=diagnostic["longest"],raw=receipt(file))
            results[seed]=pair
    finally:
        session.close()
    return results


if __name__=="__main__":
    configure()
    out=read(EXT/"act1-route-results.json")
    loops=witness_loop(models()[0])
    save(OUT/"loop-witness.json",loops)
    guards=compare_route_files(out)
    save(OUT/"route-terminal-witnesses.json",witness_routes(guards))
    print("Reviewed route guard",guards["gate"],"new streaks",len(guards["new_streak_32"]),flush=True)
