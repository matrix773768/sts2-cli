"""Validate the complete chain and summarize prospective and actual evidence."""
from collections import Counter
from statistics import fmean
from statistics import fmean
from time import perf_counter, time

import torch

from large_paths import DRAWS, LOOP1, OUT, RAW, ROOMS, cutoff, open_pin, pin, read, save
from large_metrics import parts, summarize
from large_roster import excluded_worlds
from analysis_search import cluster_interval
from pipeline import digest, selected


def retained_pick(scores, endpoints, native_order):
    i=selected([scores[j] for j in native_order],[endpoints[j] for j in native_order])
    return native_order[i]


def deployed_pair_stats(rows, intervals=False):
    model_keys=list(rows[0]["scores"])
    stats={}
    for model in model_keys:
        gains=[]
        rescue=added=affected=changed=alt=0
        for row in rows:
            endpoints=row["endpoints"]
            order=row["native_order"]
            base=retained_pick(row["scores"]["J-B"],endpoints,order)
            score=row["scores"][model]
            picked=retained_pick(score,endpoints,order)
            affected+=picked!=int(score[1]>score[0])
            alt+=picked
            changed+=picked!=base
            first,second=row["wins"][base],row["wins"][picked]
            rescue+=sum(not a and b for a,b in zip(first,second,strict=True))
            added+=sum(a and not b for a,b in zip(first,second,strict=True))
            gain=fmean(b-a for a,b in zip(row["payoffs"][base],row["payoffs"][picked],strict=True))
            gains.append(dict(seed=row["seed"],room=row["room"],gain=gain))
        stats[model]=dict(changed=changed,picked_alt=alt,rescues=rescue,added=added,
                          affected_by_gate_or_native_tie=affected,gain=fmean(r["gain"] for r in gains))
        if intervals:
            stats[model]["ci95"]=cluster_interval(gains)[1]
    return stats


def audit(point, base, seen, keys, roster_exclusions):
    prod, fit=point["production"], point["training"]
    gen=point["gen"]
    assert prod["complete"] and prod["policy"]["gen"]==gen and prod["policy"]["weight"]==base
    q=read(open_pin(prod["compact"]))
    assert q["policy"]==prod["policy"] and q["selected"]==prod["selected"]
    assert seen.isdisjoint(point["worlds"]) and roster_exclusions.isdisjoint(point["worlds"])
    assert set(point["worlds"])=={x["seed"] for x in q["rows"]}
    seen.update(point["worlds"])
    chosen={x["id"]:x for x in q["selected"]}
    actual=dict()
    extra=Counter()
    for row in q["rows"]:
        assert row["verified"] and len(row["proof"])==64
        group=row.get("group")
        if group is None:
            continue
        k=group["root"]["id"]
        active_keys=group["keys"]
        assert len(active_keys)==DRAWS and len(set(active_keys))==DRAWS
        assert keys.isdisjoint(active_keys)
        keys.update(active_keys)
        for route in group["mix"]["routes"]:
            terminal=bool(route["endpoint"].get("terminal"))
            labels=[x for x in group["labels"] if x["candidate"]==route["id"]]
            assert [x["sample"] for x in labels]==(active_keys[:1] if terminal else active_keys)
            assert all(x["verified"] and x["proof"]["status"]=="verified" and len(x["proof"]["sha256"])==64 for x in labels)
            if terminal:
                assert labels[0]["fight"]["hp"]==route["endpoint"]["hp"]
            extra["all_executed_routes"]+=len(labels)
        if k in chosen:
            assert chosen[k]["seed"]==row["seed"] and chosen[k]["key_sha"]==digest(active_keys)
            assert k not in actual
            actual[k]=group
    assert actual.keys()==chosen.keys()
    trace=read(open_pin(fit["hp_training"]["sampler_trace"]))
    assert len(trace["groups"])==len(chosen) and set(trace["groups"])==chosen.keys()
    assert Counter(trace["order"])==dict.fromkeys(range(len(chosen)),4)
    state=torch.load(open_pin(fit["hp_training"]["weight"]),weights_only=False,map_location="cpu")
    assert state["parent"]==base and state["gen"]==gen and state["source"]==fit["feature"]
    assert state["order"]==fit["hp_training"]["sequence_sha"] and state["optimizer"]["state"] and state["sampler"]
    pre=read(open_pin(read(OUT/f"gen-{gen:02}-before.json")["asset"]))
    post=read(open_pin(fit["diagnostic"]))
    assert {r["id"] for r in pre["rows"]}=={r["id"] for r in post["rows"]}==chosen.keys()
    assert post["parent"]==base and pre["before_training"] and pre["policy"]==prod["policy"]
    for a,b in zip(pre["rows"],post["rows"],strict=True):
        assert all(b["scores"][label]==value for label,value in a["scores"].items())
        assert a["keys"]==b["keys"]==actual[b["id"]]["keys"]
        routes=actual[b["id"]]["mix"]["routes"]
        b["endpoints"]=[dict(terminal=bool(x["endpoint"].get("terminal")),hp=x["endpoint"]["hp"]) for x in routes]
        b["native_order"]=sorted(range(2),key=lambda j:routes[j]["native"])
    for panel in point["evaluation"]["panels"].values():
        assert panel["verified"]==panel["expected"]
    total=dict(extra,gen=gen,source_worlds=len(point["worlds"]),roots=len(chosen),
               nominal_routes=2*DRAWS*len(chosen),actual_routes=sum(sum(x["executions"]) for x in post["rows"]),
               selected_rooms=Counter(q["room"] for q in chosen.values()),
               suffix_C=sum(x["suffix_C"] for x in post["rows"]),
               natural_fights=len(q["rows"]),natural_C=fit["counts"]["natural_C"], updates=fit["hp_training"]["updates"],
               presentations=fit["hp_training"]["group_presentations"],source_counts=prod["source_counts"],
               failed_group_roots=prod["failures"],trace=fit["hp_training"]["sampler_trace"],
               native_pair_diagnostic=deployed_pair_stats(post["rows"],True))
    return total,post["rows"]


def run():
    started=perf_counter()
    pilot=read(OUT/"pilot.json")
    design=read(OUT/"formal-design.json")
    progress=read(OUT/"generation-progress.json")
    library=read(LOOP1/"historical-diagnostic.json")
    baseline=design["initial"]
    pilot_worlds=set(pilot["worlds"])
    taken, opened,_=excluded_worlds()
    tested=[]
    seen=set(pilot_worlds)
    used_keys=set()
    rows_all=[]
    bounds=[]
    for x in progress["points"]:
        if time()+25>=cutoff("safe"):
            break
        tick=perf_counter()
        report,rows=audit(x,baseline,seen,used_keys,taken|opened)
        assert report["roots"]==design["dose"] and report["selected_rooms"]==design["quotas"]
        baseline=x["training"]["hp_training"]["weight"]
        report["verified_s"]=perf_counter()-tick
        tested.append(report)
        rows_all.extend(rows)
        bounds.append((report["gen"],len(rows)))
        print("analysis audited G",report["gen"],"roots",report["roots"],"executions",report["actual_routes"],flush=True)
    combined={}
    for name,rows in (("whole_chain",rows_all),("forward_after_initial",rows_all[(bounds[0][1] if bounds else 0):])):
        combined[name]={part:dict(summarize(sub,part=="all"),
                                  native_pair_diagnostic=deployed_pair_stats(sub,part=="all"))
                        for part,sub in parts(rows) if sub}
    totals=Counter()
    sources=Counter()
    for row in tested:
        totals.update({k:row[k] for k in ("roots","nominal_routes","actual_routes","all_executed_routes",
                                         "natural_fights","natural_C","suffix_C","updates","presentations")})
        sources.update(row["source_counts"])
    totals["source_worlds"]=len(seen)-len(pilot_worlds)
    total=dict(generations=tested,totals=totals,source_counts=sources,historical=library,combined=combined,
               stop=progress["stop"],audit_elapsed=perf_counter()-started,
               complete=len(tested)==len(progress["points"]))
    data=RAW/"diagnostic"/"pooled-rows.json.gz"
    save(data,dict(rows=rows_all,counts=bounds))
    save(OUT/"analysis.json",dict(total,pooled=pin(data)))
    print("analysis complete",len(tested),dict(totals),flush=True)


if __name__=="__main__":
    run()
