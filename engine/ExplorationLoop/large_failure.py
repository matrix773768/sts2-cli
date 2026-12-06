"""Archive the halted generation and reproduce only its failed entrance shard."""
from collections import Counter
from statistics import fmean
from time import perf_counter
import sys

from large_paths import DRAWS, OUT, RAW, ROLL_BUDGET, open_pin, pin, read, save
from large_play import BLOCK, configure
from pipeline import digest
import general_runtime
import loop1_play as native


def recover_partials(gen, folder, identity):
    plans, shards, failures = [], [], []
    worlds, planned = set(), set()
    n_groups = n_routes = natural_c = 0
    for wave in sorted(folder.glob("wave-*-plan.json.gz")):
        plan = read(wave)
        assert plan["policy"]==identity
        plans.append(pin(wave))
        items=plan["entries"]
        slate={x["seed"] for x in items}
        assert len(slate)==len(items) and planned.isdisjoint(slate)
        planned.update(slate)
        name=wave.name.split("-plan.")[0]
        for shard in sorted((folder/name).glob("*.json.gz")):
            ref=pin(shard)
            begin=BLOCK*int(shard.name.split(".")[0])
            data=read(shard)
            want=items[begin:begin+BLOCK]
            if ".failure." in shard.name:
                assert data["entrances"]==want and data["policy"]==identity
                failures.append(ref)
                continue
            assert data["entrances"]==digest(want) and data["policy"]==identity
            shards.append(ref)
            for row,entry in zip(data["rows"],want,strict=True):
                assert row["verified"] and row["provenance"]==entry and row["seed"] not in worlds
                worlds.add(row["seed"])
                natural_c+=len(row["fight"]["cs"])
                if not (group:=row.get("group")):
                    continue
                assert group["weight"]==identity["weight"] and len(set(group["keys"]))==DRAWS
                assert len(group["mix"]["routes"])==2
                for label in group["labels"]:
                    assert label["verified"] and label["proof"]["status"]=="verified"
                n_routes+=len(group["labels"])
                n_groups+=1
    return dict(gen=gen,policy=identity,files=shards,failures=failures,plans=plans,
                planned_worlds=len(planned),verified_worlds=len(worlds),
                verified_groups=n_groups,actual_routes=n_routes,natural_C=natural_c,
                unadmitted_planned_worlds=len(planned-worlds),entered_learning=False)


def reproduce(case, policy, dest):
    rows=[]
    configure()
    native.p.torch.set_num_threads(1)
    general_runtime.RAW=RAW
    runtime=native.Producer()
    try:
        native.LIVE=runtime
        native.load_policy(policy["weight"])
        for token in case["entrances"]:
            e=native.entrance(token)
            req=dict(e["job"], transition_limit=ROLL_BUDGET, audit_capture=True)
            w,_,clock=runtime.run(req, engine="research")
            summary=dict(seed=e["seed"],offset=e["offset"],room=e["room"],enc=e["job"]["enc"],
                         status=w["status"],settled=len(w["settled"]),steps=w.get("steps"),
                         native_fields=sorted(w),timing=clock,
                         invalid_actions=sum(z["stats"].get("invalid",0) for z in w["search_log"]))
            if len(w["settled"])==1:
                fight=native.valid_fight(e,w,ROLL_BUDGET)
                summary.update(hp=fight["hp"],win=fight["win"],potions=fight["potions"])
            else:
                raw=dest/f'{e["seed"]}.json.gz'
                save(raw,dict(entry=e,policy=policy,result=w))
                summary["record"]=pin(raw)
            rows.append(summary)
    finally:
        runtime.close()
    return rows


def control():
    recorded=read(OUT/"failure-diagnostic.json")
    failures={x["seed"] for x in recorded["probes"] if x["settled"]==0}
    if not failures:
        return
    policy=recorded["recovered"]["policy"]
    tokens=[]
    for ref in recorded["recovered"]["failures"]:
        tokens.extend(x for x in read(open_pin(ref))["entrances"] if x["seed"] in failures)
    progress=read(OUT/"generation-progress.json")
    baseline=dict(policy,arm="J-B",weight=progress["base"])
    results=reproduce(dict(entrances=tokens),baseline,RAW/"failure-diagnostic"/"control")
    save(OUT/"failure-control.json",dict(policy=baseline,probes=results,training=False))
    print("frozen J-B control",[(r["seed"],r["status"],r["steps"]) for r in results],flush=True)


def main():
    progress=read(OUT/"generation-progress.json")
    failure=progress["stop"]
    if not failure or failure["reason"]!="engineering_or_native_failure":
        return
    t=perf_counter()
    gen=failure["gen"]
    partial=read(OUT/f"gen-{gen:02}-production.json")
    folder=RAW/"production"/f"gen-{gen:02}"
    recovered=recover_partials(gen,folder,partial["policy"])
    save(OUT/f"gen-{gen:02}-recovered-incomplete.json",recovered)
    dest=RAW/"failure-diagnostic"
    probes=[]
    for ref in recovered["failures"]:
        item=read(open_pin(ref))
        matched=reproduce(item,partial["policy"],dest)
        probes.extend(matched)
    save(OUT/"failure-diagnostic.json",dict(original=failure,recovered=recovered,probes=probes,
                 seconds=perf_counter()-t,training_resumed=False))
    print("recovered incomplete",recovered["verified_worlds"],recovered["verified_groups"],recovered["actual_routes"],
          "native replay statuses",[(x["seed"],x["status"],x["settled"],x["steps"]) for x in probes],flush=True)


def witness():
    evidence=read(OUT/"failure-diagnostic.json")
    cases=[]
    for trace in evidence["probes"]:
        if "record" not in trace:
            continue
        w=read(open_pin(trace["record"]))["result"]
        declined=[]
        for menu in w["search_log"]:
            if "chosen" not in menu:
                continue
            candidates=menu["options"]
            chosen=candidates[menu["chosen"]]["end"]
            wins=[x["end"]["hp"] for x in candidates if x["end"].get("terminal") and x["end"]["hp"]>0]
            if chosen.get("terminal") or not wins:
                continue
            score=menu["scores"][menu["chosen"]]
            declined.append(dict(steps=menu["step"],turn=menu["turn"],available_win_hp=max(wins),
                                 chosen_score=score,player_hp=chosen["hp"],
                                 enemy_hp=[e["hp"] for e in chosen["enemies"]]))
        summary=dict(world=trace["seed"],status=w["status"],steps=w["steps"],menus=len(w["search_log"]),
                     unsupported=w.get("unsupported"),invalid=trace["invalid_actions"],
                     continuation_over_available_win=len(declined),first=declined[0] if declined else None,
                     last=declined[-1] if declined else None,
                     visible_hp_patterns=Counter(str([q["player_hp"],q["enemy_hp"],q["available_win_hp"]])
                                                 for q in declined),record=trace["record"])
        if declined:
            gaps=[q["chosen_score"]-q["available_win_hp"] for q in declined]
            summary["prediction_gap_HP"]=dict(min=min(gaps),mean=fmean(gaps),max=max(gaps))
        cases.append(summary)
    save(OUT/"failure-witness.json",dict(cases=cases,training=False))


if __name__=="__main__":
    handlers={"witness":witness,"control":control}
    handlers[sys.argv[1]]() if len(sys.argv)>1 else main()
