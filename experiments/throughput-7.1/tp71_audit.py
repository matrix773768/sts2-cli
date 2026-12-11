"""Attribute O96 work to the actual outcomes and observe cumulative search yield."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
from time import perf_counter, process_time
import sys

from tp71_build import HERE, OLD, ROOT, open_pin, pin, read

sys.path.insert(0,str(HERE.with_name("throughput-7")))
from plan_audit import execution, save

CHECKS=(8,16,32,48,64,96)


def identify(q,b,c):
    if execution(q):
        return "A_B_accept" if b else "A_endpoint"
    if b:
        return "B_unavailable" if b["quote"] is None else "B_margin"
    if c:
        assert not q["options"]
        return "C_override" if c["applied"] else "C_actor"
    if not q["options"]:
        return "D_no_endpoint"
    if len(q["options"])==1 and q["has_reference"]:
        return "E_single_reference"
    if len(q["options"])==1:
        return "F_single_nonreference"
    return "G_other"


def pairs(body):
    proof=body["proof"]
    assert proof["verified"] and not proof["invalid"]
    conditions={ch:{r["step"]:r for r in proof["conditional_"+ch]} for ch in ("B","C")}
    tape=proof["actions"]
    origin=proof["fight"]["entry_step"]
    for q in proof["queries"]:
        at=q["step"]
        index=at-origin
        b,c=(conditions[ch].get(at) for ch in ("B","C"))
        assert (not b or bool(b["applied"])==("chance_override" in q)) and (not c or c["chosen"]==tape[index])
        kind=identify(q,b,c)
        sel=execution(q)
        actual=(q["options"][sel[1]]["actions"] if sel else [tape[index]])
        assert actual==tape[index:index+len(actual)]
        random=[p for p in q["prefixes"] if "event" in p]
        starts=lambda p:p["prefix"][0] if p["prefix"] else p["reveal_action"]
        first=Counter(starts(p) for p in random)
        groups=Counter((starts(p),p["reveal_action"],p["event"],p["binding"]["action"]) for p in random)
        stats=q["stats"]
        assert stats["steps"]<=96 and len(random)==stats["chance"] and len(q["options"])==q["count"]
        endpoint_first=sorted({o["actions"][0] for o in q["options"]})
        scored="scores" in q
        # ExactScore.values performs one forward over the nonterminal subset.
        evaluated=sum(o["end"].get("terminal") is not True for o in q["options"]) if scored else 0
        b_samples=b["samples"] if b else []
        c_samples=c["samples"] if c else []
        b_forward=sum(r["status"]=="FirstC" for r in b_samples)
        c_forward=sum(r["status"]=="FirstC" for r in c_samples)
        hard=proof["entry"]["room"] in ("Elite","Boss")
        assert not hard or not c
        row=dict(step=at,turn=q["turn"],kind=kind,legal=q["legal"],deck_size=q["deck_size"],pending=q["pending_root"],
            actor=q["actor"],actual=tape[index],queued=bool(sel),executed=len(actual),
            transitions=stats["steps"],wall_ns=q["generation_ns"],reference_stop=stats["reference_stop"],
            stops=stats["stops"],reached_cap=stats["steps"]==96,frontier=stats["budget_frontiers"],
            duplicate_endpoints=stats["duplicates"],ambiguous_endpoints=stats["uncertain_kept"],
            endpoints=len(q["options"]),endpoint_first=endpoint_first,random_first=dict(sorted(first.items())),
            random=len(random),same_binding_barrier_repeats=len(random)-len(groups),
            immediate=sum(not p["prefix"] for p in random),endpoint_scored=scored,
            evaluated=evaluated,endpoint_jb=bool(evaluated) and not hard,endpoint_b40=bool(evaluated) and hard,
            b_samples=len(b_samples),c_samples=len(c_samples),
            b_verified=sum(r["verified"] for r in b_samples),c_verified=sum(r["verified"] for r in c_samples),
            b_physical=sum(r["physical"] for r in b_samples),c_physical=sum(r["physical"] for r in c_samples),
            conditional_jb=(0 if hard else b_forward)+c_forward,conditional_b40=b_forward if hard else 0)
        yield row,q,b,c,random


def tally(bucket,row):
    for key in ("transitions","wall_ns","endpoints","random","immediate","same_binding_barrier_repeats",
                "endpoint_scored","evaluated","endpoint_jb","endpoint_b40","reached_cap","b_samples","c_samples",
                "b_verified","c_verified","b_physical","c_physical","conditional_jb","conditional_b40",
                "executed","queued","duplicate_endpoints"):
        bucket[key]+=row[key]
    bucket["roots"]+=1
    bucket["roots_with_barriers"]+=bool(row["random"])
    bucket["endpoint_first_actions"]+=len(row["endpoint_first"])
    bucket["random_first_actions"]+=len(row["random_first"])
    bucket["reference_stop/"+row["reference_stop"]]+=1
    bucket["actor_unchanged"]+=row["actor"]==row["actual"]


def summarize(hist):
    per=defaultdict(Counter)
    for row in hist:
        for key in ("all",row["band"]):
            tally(per[key+"/all"],row)
            tally(per[key+"/"+row["kind"]],row)
    return {k:dict(v) for k,v in sorted(per.items())}


def archive(job):
    start,cpu=perf_counter(),process_time()
    artifact=HERE.with_name("throughput-6")/"archive.json"
    index=artifact.with_name("external-index.json.gz")
    assert sha256(index.read_bytes()).hexdigest()==read(artifact)["index"]
    refs={r["path"]:r for r in read(index)}
    manifest=OLD/"full-audit-output/capacity-x.json.gz"
    verified=read(open_pin(refs[pin(manifest)["path"]]))
    out=ROOT/job
    out.mkdir(exist_ok=False)
    rows=[]
    for label in verified["labels"]:
        ref=label["file"]
        assert refs[ref["path"]]==ref
        body=read(open_pin(ref))
        assert label["digest"]==body["digest"]
        band=f'{label["act"]}/{label["tier"]}'
        rows.extend(row|dict(id=label["id"],seed=label["seed"],band=band,enc=body["proof"]["query"]["enc"])
                    for row,*_ in pairs(body))
    assert len(rows)==54900 and sum(row["queued"] for row in rows)==26007
    destination=out/"roots.json.gz"
    # The existing serializer accepts integer keys, as required by native action IDs.
    save(destination,rows)
    save(out/"result.json",dict(job=job,old_audit=pin(manifest),source_index_sha256=sha256(index.read_bytes()).hexdigest(),
        roots=pin(destination),battles=len(verified["labels"]),groups=summarize(rows),cpu_s=process_time()-cpu,
        wall_s=perf_counter()-start))
    print(len(rows),"historical roots",flush=True)


def observation(row,q,c,barriers,s):
    t=s["search"]
    marks=t["admitted_at"]
    random=t["barrier_at"]
    assert len(marks)==len(q["options"]) and len(random)==len(barriers)
    assert len(t["duplicate_at"])==row["duplicate_endpoints"]
    assert not marks or marks==sorted(set(marks)) and marks[-1]<=row["transitions"]
    assert not random or random==sorted(set(random)) and random[-1]<=row["transitions"]
    assert s["branch_forwards"]<=s["branch_encodes"]<=row["transitions"]
    viable=[]
    if q.get("scores"):
        candidates=[i for i,opt in enumerate(q["options"]) if opt["end"].get("terminal") is not True or opt["end"]["hp"]>0]
        if candidates:
            best=max(q["scores"][i] for i in candidates)
            viable=[i for i in candidates if q["scores"][i]>=best-1.]
    sel=execution(q)
    competitive={}
    for i in viable:
        competitive.setdefault(q["options"][i]["actions"][0],marks[i])
    competitive_at=sorted(competitive.values())
    first=lambda p:p["prefix"][0] if p["prefix"] else p["reveal_action"]
    first_budget={}
    for p, tick in zip(barriers,random,strict=True):
        first_budget.setdefault(first(p),tick)
    # This is coverage of the final C set by observed random prefixes.
    # Actor fallback and diversity picks can be proposed before any barrier.
    cmenu=[item["path"][0] for item in c["candidates"]] if c else None
    c_reference=None
    c_active=[]
    if cmenu:
        assert cmenu[0]==q["actor"] and len(cmenu)<=4
        c_reference=next(tick for p,tick in zip(barriers,random,strict=True) if p["reference"])
        c_active=[next(tick for p,tick in zip(barriers,random,strict=True)
                       if not p["prefix"] and p["reveal_action"]==item["path"][0])
                  for item in c["candidates"] if item["reason"]=="immediate-active-random"]
    return dict(branch_encodes=s["branch_encodes"],branch_forwards=s["branch_forwards"],search_cpu_ns=s["cpu_ns"],
        search_cycles=s["thread_cycles"],hp=s["board"]["hp"],energy=s["board"]["energy"],mask=s["mask"],
        first_barrier=random[0] if random else None,first_end=marks[0] if marks else None,
        second_end=marks[1] if len(marks)>1 else None,
        second_competitive_first=competitive_at[1] if len(competitive_at)>1 else None,
        selected_at=marks[sel[1]] if sel else None,cmenu=cmenu,c_reference=c_reference,c_active=c_active,
        c_action_reasons=[item["reason"] for item in c["candidates"]] if c else None,
        c_menu_barriers=[first_budget.get(i) for i in cmenu] if cmenu else None,
        checkpoints={str(k):[sum(i<=k for i in marks),sum(i<=k for i in random),
            len({q["options"][i]["actions"][0] for i,tick in enumerate(marks) if tick<=k}),
            sum(i<=k for i in competitive_at),sum(i<=k for i in first_budget.values())] for k in CHECKS})


def diagnostic(job, name):
    folder=ROOT/job
    ledger=[]
    for path in sorted(folder.glob("lane-*.jsonl")):
        with path.open("rb") as stream:
            ledger.extend(map(json.loads,stream))
    assert len(ledger)==read(folder/"result.json")["completed"]==144
    records=[]
    for entry in ledger:
        body=read(open_pin(entry["file"]))
        pairs_at=list(pairs(body))
        traces=body["search_observation"]
        assert len(traces)==len(pairs_at)
        assert entry["o96_profile"]["tp2_forward_calls"]==sum(s["branch_forwards"] for s in traces)
        for (row,q,_,c,barriers),source in zip(pairs_at,traces,strict=True):
            assert row["step"]==source["step"]
            records.append(row|observation(row,q,c,barriers,source)|dict(id=entry["id"],band=f'{entry["act"]}/{entry["tier"]}'))
    groups=defaultdict(Counter)
    for row in records:
        for band in ("all",row["band"]):
            for kind in ("all",row["kind"]):
                group=groups[band+"/"+kind]
                for key in ("search_cpu_ns","search_cycles","branch_forwards","branch_encodes"):
                    group[key]+=row[key]
    save(ROOT/(name+".json.gz"),dict(records=records,groups=dict(groups)))
    print(len(records),"instrumented roots",flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("archive","diagnostic"))
    cli.add_argument("job")
    cli.add_argument("--output",default="search-process")
    args=cli.parse_args()
    assert all(s.isascii() and s.replace("-","").isalnum() for s in (args.job,args.output))
    if args.action=="archive":
        archive(args.job)
    else:
        diagnostic(args.job,args.output)
