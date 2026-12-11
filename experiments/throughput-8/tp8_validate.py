"""Independently read published FULL evidence and validate each search arm's contract."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from statistics import fmean
from time import perf_counter, process_time
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.with_name("throughput-3")))
from audit_host import CORE, query_for, rank_native, p, without_times
from native22 import certified_quotes, first_world_key, make_keys, ordered_candidates, pick
from pipeline import selected
from tp8_build import ROOT, open_pin, pin, read, save

ORDINARY={"Weak","Normal","Ordinary"}
STOPS={"unknown_draw","mechanism_rng"}


def execution(query):
    if "ending_recovery" in query:
        return query["ending_recovery"]["executed"]
    if "chance_override" in query:
        return query["chance_override"]
    return query.get("chosen")


def offset(query):
    return (len(query["prefix"]) if query.get("tp8_natural") else 0)+len(query.get("tp8_resume",()))


def validate_policy(case, body, arm):
    proof=body["proof"]
    context=proof["query"]
    tape=proof["actions"]
    assert proof["verified"] and not proof["invalid"] and proof["fight"]["entry_step"]==0
    queries=proof["queries"]
    assert [q["step"] for q in queries]==sorted({q["step"] for q in queries})
    offers={r["step"]:r for r in body["search_offers"]}
    bs={r["step"]:r for r in proof["conditional_B"]}
    cs={r["step"]:r for r in proof["conditional_C"]}
    assert len(offers)==len(body["search_offers"])==len(cs)==len(proof["conditional_C"]) and offers.keys()==cs.keys()
    assert len(bs)==len(proof["conditional_B"]) and not bs.keys()&cs.keys()
    assert (bs.keys()|cs.keys())<={q["step"] for q in queries}
    events={r["step"]:r["search"] for r in body.get("search_observation",())}
    published=Counter()
    for i,q in enumerate(queries):
        step=q["step"]
        assert 0<=step<len(tape)
        scoped=(case["act"]==2 and proof["entry"]["room"] in ORDINARY and (not context.get("tp8_first_only") or step==0))
        budget={"o64":64,"o32":32}.get(arm,96) if scoped else 96
        decision=q.get("tp8_search")
        early=decision is not None and decision["early_c"] is True
        assert q["stats"]["steps"]<=budget and len(q["options"])==q["count"]
        if budget!=96:
            assert decision==dict(budget=budget,early_c=False)
        elif early:
            assert arm=="early-c32" and scoped and decision==dict(budget=96,early_c=True)
            assert q["stats"]["steps"]==32 and q["count"]==0 and q["legal"]>1 and step in cs
            assert q["stats"]["reference_stop"] in STOPS and not q["has_reference"]
            barriers=[j for j,row in enumerate(r for r in q["prefixes"] if "event" in r)
                      if row["reference"] and row["event"]==q["stats"]["reference_stop"]]
            assert len(barriers)==1
            if step in events:
                assert events[step]["barrier_at"][barriers[0]]<=32 and not events[step]["admitted_at"]
            published["early"]+=1
        else:
            assert decision is None
        published.update(roots=1,transitions=q["stats"]["steps"],search_ns=q["generation_ns"],endpoints=q["count"])
        b,c=bs.get(step),cs.get(step)
        if b:
            assert [r["key"] for r in b["samples"]]==first_world_key(proof["seed"],offset(context)+step)
            quote=fmean(r["quote"] for r in b["samples"]) if all(r["verified"] for r in b["samples"]) else None
            eligible=quote is not None and q["scores"][b["chosen"]]-quote>1
            assert b["quote"]==quote and b["applied"]==eligible==("chance_override" in q)
        if c:
            offer=offers[step]
            assert not q["options"] and c["actor"]==q["actor"] and len(offer["bindings"])==q["legal"]
            menu=ordered_candidates(dict(bindings=offer["bindings"], actor=q["actor"],masked=offer["masked"],prefixes=q["prefixes"]))[:4]
            keys=make_keys(dict(id=f'{proof["seed"]}:{offset(context)+step}'),"online-C",2)
            assert menu==c["candidates"] and len(c["samples"])==2*len(menu)
            assert [(r["candidate"],r["i"],r["key"]) for r in c["samples"]]==[(o["id"],j,k) for o in menu for j,k in enumerate(keys)]
            estimates=certified_quotes([(r,True if r["verified"] else None) for r in c["samples"]],menu)
            assert estimates==c["estimates"] and pick(estimates,menu)==c["chosen"]==tape[step]
            assert c["applied"]==(q["actor"]!=tape[step])==("first_override" in q)
        if "scores" in q:
            ends=[o["end"] for o in q["options"]]
            winner=selected(q["scores"],ends)
            reply=q.get("chosen",q.get("score_only"))
            assert winner==reply%len(ends) and (b is None or b["chosen"]==winner)
            model="b40" if proof["entry"]["room"] in {"Elite","Boss"} else "jb"
            published["endpoint_"+model]+=any(e.get("terminal") is not True for e in ends)
        winner=execution(q)
        if winner is not None:
            path=q["options"][winner]["actions"]
            assert tape[step:step+len(path)]==path
            assert i+1==len(queries) or queries[i+1]["step"]>=step+len(path)
        for name,references in (("b",b),("c",c)):
            if references is not None:
                published.update({name+"_quotes":1,name+"_applied":references["applied"],name+"_samples":len(references["samples"]),
                    name+"_transitions":sum(r["physical"] for r in references["samples"]),
                    name+"_forwards":sum(r["status"]=="FirstC" for r in references["samples"]),
                    name+"_verified":sum(r["verified"] for r in references["samples"])})
                for sample in references["samples"]:
                    native=sample.get("native_profile",{})
                    for stage in ("snapshot_ns","world_ns","actor_encoding_ns","actor_forward_ns","physics_ns"):
                        published[name+"_native_"+stage]+=native.get(stage,0)
    assert proof["short_verified"]==published["b_verified"]+published["c_verified"]
    return published


@lru_cache(maxsize=4)
def cases(panel):
    return {r["id"]:r for r in read(panel)["cases"]}


def ledger(inputs):
    path,panel,arm=inputs
    start=process_time()
    roster=cases(panel)
    rows=[]
    with path.open("rb") as stream:
        for line in stream:
            assert line.endswith(b"\n")
            item=p.orjson.loads(line)
            case=roster[item["id"]]
            body=read(open_pin(item["file"]))
            proof=body["proof"]
            assert proof["query"]==case.get("study_query",query_for(case)) and proof["seed"]==case["menu"]["seed"]
            fields=tuple(case["source"]) if proof["query"].get("tp8_natural") else rank_native.INVENTORY
            rank_native.equal(case["source"],proof["entry"]["source"],fields)
            semantic=without_times(proof)
            core=sha256(p.orjson.dumps({k:semantic[k] for k in CORE},option=p.orjson.OPT_SORT_KEYS)).hexdigest()
            assert core==item["digest"]==body["digest"]
            assert proof["actual_proof"]["actions"]==[r[2] for r in proof["fight"]["actions"]]
            assert proof["actions"]==[r[1] for r in proof["fight"]["actions"]]
            assert 1+proof["short_verified"]==1+item["short"]==sum(m["host"]["jobs"] for m in body["meters"])
            assert item["end"]>=item["verified"]>=item["collected"]>=item["start"]
            metrics=validate_policy(case,body,arm)
            trace=body["battle_observation"]
            fight=proof["fight"]
            remaining=proof["actual_proof"].get("ov_enemies")
            first=proof["queries"][0] if proof["queries"] else None
            root_metrics=None
            if proof["query"].get("tp8_first_only") and first:
                chosen=execution(first)
                c=next((q for q in proof["conditional_C"] if q["step"]==0),None)
                b=next((q for q in proof["conditional_B"] if q["step"]==0),None)
                score=None
                if c:
                    index=next(row["id"] for row in c["candidates"] if row["path"][0]==c["chosen"])
                    score=c["estimates"].get(index)
                elif chosen is not None:
                    score=first["scores"][chosen]
                elif b:
                    score=b["quote"]
                event=next((r for r in body.get("search_observation",()) if r["step"]==0),None)
                root_metrics=dict(root_actor=first["actor"],root_first=proof["actions"][0],root_prediction=score,
                    root_transitions=first["stats"]["steps"],root_wall_ms=first["generation_ns"]/1e6,
                    root_cpu_ms=event["cpu_ns"]/1e6 if event else None,root_tick=(event["search"]["admitted_at"][chosen]
                                                           if event and chosen is not None else None),
                    root_forward=event["branch_forwards"] if event else None)
            historic=case.get("historical")
            historical_equal=None if historic is None else (
                [r[1:] for r in fight["actions"]]==historic["actions"] and all(fight[k]==v for k,v in historic.items() if k!="actions"))
            rows.append(dict(id=item["id"],seed=proof["seed"],tier=item["tier"],act=item["act"],enc=proof["entry"]["encounter"],
                actual_hp=fight["entry"],max_hp=fight["before"][0],hp=fight["hp"],win=fight["win"],potions=fight["potions"],
                turns=len(trace["turns"]) if trace["turns"] is not None else max((q["turn"] for q in proof["queries"]),default=0),
                enemies=remaining,actions=len(proof["actions"]),query=case["scenario"],deck=len(case["source"]["deck"]),
                offers=len(body["search_offers"]),full_proof=sha256(p.orjson.dumps(semantic,option=p.orjson.OPT_SORT_KEYS)).hexdigest(),
                historic_equal=historical_equal,file=item["file"],metrics=dict(metrics),
                counters=item.get("o96_profile",{}),score=item.get("score_profile",{}),
                writer_ns=item.get("writer",{}).get("cpu_ns",0),actual_actor=(trace["profile1"] or {}).get("actor_calls",0),
                root_metrics=root_metrics,
                collector_ns=item["collector_cpu_cycles"][0],host_ns=item["host_cpu_cycles"][0],proof_ns=item["verifier_cpu_cycles"][0],
                collector_wall=item["stages"]["native"],proof_wall=item["stages"]["proof"], end=item["end"]))
    return rows,process_time()-start


def validate(jobs, workers):
    start,cpu=perf_counter(),process_time()
    offline=0
    records={}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for name in jobs:
            folder=ROOT/name
            launch=read(folder/"launch.json")
            arm=launch["arguments"][1]
            result=read(folder/"result.json")
            panel=open_pin(result["panel"])
            refs=[(p,panel,arm) for p in sorted(folder.glob("lane-*.jsonl"))]
            rows=[]
            for verified,work in pool.map(ledger,refs):
                rows.extend(verified)
                offline+=work
            rows.sort(key=lambda r:r["id"])
            assert len(rows)==len({r["id"] for r in rows})==launch["cases"]==result["completed"]
            pool_state=read(folder/"pool-control.json")
            assert pool_state["exit"]==0 and not pool_state["active_handlers"]
            receipt,=(folder/"jobs").glob("*.json")
            job=read(receipt)
            assert not job["forced"] and not job["active_after"] and not job["exit"]
            manifest=folder/"tp8-validated.json.gz"
            save(manifest,dict(arm=arm,panel=result["panel"],rows=rows))
            records[name]=dict(manifest=pin(manifest),count=len(rows),job=pin(receipt),result=pin(folder/"result.json"))
            print(name,len(rows),"FULL",sum(r["metrics"].get("early",0) for r in rows),"Early-C",flush=True)
    return dict(records=records,wall_s=perf_counter()-start,cpu_s=process_time()-cpu+offline)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("report")
    cli.add_argument("jobs",nargs="+")
    cli.add_argument("--workers",type=int,default=8)
    args=cli.parse_args()
    assert all(n.isascii() and n.replace("-", "").isalnum() for n in (args.report,*args.jobs))
    save(ROOT/(args.report+".json"),validate(args.jobs,args.workers))
