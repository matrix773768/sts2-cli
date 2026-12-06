"""Choose representative C-bearing menus before any new conditional values exist."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter, time

import night_portfolio_runtime as runtime
from loop_select import axes, redundant
from night_portfolio_paths import B, JB, NAMES, OUT, P2B, RAW, WORKERS, checked, cutoff, digest, pin, read, save


def candidates(entry,m,teacher_scores):
    options=m["options"]
    anchor=m["chosen"]
    base=options[anchor]["end"]
    eligible=[i for i,o in enumerate(options) if i!=anchor and
              (not o["end"].get("terminal") or o["end"]["hp"]>0) and
              o["end"]!=base and not redundant(base,o["end"]) and
              not (base.get("terminal") and o["end"].get("terminal"))]
    if not eligible:
        return None
    votes=Counter(j for name,(j,_) in teacher_scores.items() if name!=JB and j in eligible)
    ident=(entry["id"],m["step"])
    broad=int(digest(["p3-broad",ident])[:4],16)%10==0
    jbs=teacher_scores[JB][1]
    if broad:
        rival=min(eligible,key=lambda j:digest(["p3-broad-order",ident,j]))
        mode="broad"
    elif votes:
        rival=min(votes,key=lambda j:(-votes[j],-jbs[j],j))
        mode="teacher_disagreement"
    else:
        rival=max(eligible,key=lambda j:(jbs[j]+.06*min(sum(axes(base,options[j]["end"])),5),-j))
        mode="competitive"
    pair=[]
    for tag,j in (("anchor",anchor),("alternative",rival)):
        o=options[j]
        pair.append(dict(id=tag,family="D",native=j,path=o["actions"],endpoint=o["end"],
                         score={n:v[j] for n,(_,v) in teacher_scores.items()}))
    return dict(routes=pair,mode=mode,axes=axes(base,options[rival]["end"]),
                other_top={n:j for n,(j,_) in teacher_scores.items()},anchor=anchor,rival=rival,
                coverage=len(options),eligible_alternatives=len(eligible))


def band(turn):
    return "early" if turn<=2 else ("middle" if turn<=4 else "late")


def scout(entry,teacher,scope):
    path=RAW/scope/"scout"/str(entry["seed"])/f"{digest(entry['id'])[:16]}.json.gz"
    if path.exists():
        row=read(path)
        assert row["entry"]==entry and row["natural_teacher"]==teacher
        return pin(path),row["summary"]
    t=perf_counter()
    rt=runtime.LIVE
    w,f,proof,timing=rt.natural(entry,teacher)
    tape=[r[1] for r in f["actions"]]
    by_band={}
    summary=Counter()
    for m in w["search_log"]:
        summary["queries"]+=1
        if "chosen" not in m or not m["has_reference"] or len(m["options"])<2:
            summary["no_deployment_or_single"]+=1
            continue
        stage=band(m["turn"])
        by_band.setdefault(stage,[]).append(m)
    deck=w["audit_root_public"]["deck"]
    assert deck==entry["deck"]
    proposals=[]
    for stage,menus in sorted(by_band.items()):
        menus.sort(key=lambda m:digest(["p3-query",entry["id"],stage,m["step"]]))
        for m in menus:
            scores={name:(m["chosen"],m["scores"]) if name==teacher else rt.menu_score(name,m["options"],deck)
                    for name in NAMES}
            anchor=scores[JB][0]
            chosen=candidates(entry,dict(m,chosen=anchor),scores)
            if chosen is None:
                summary["no_differentiated_C_pair"]+=1
                continue
            step=m["step"]
            ref=m["options"][m["chosen"]]["actions"]
            assert tape[step:step+len(ref)]==ref
            job=dict(entry["job"],prefix=entry["job"]["prefix"]+tape[:step])
            observed,_,_=rt.play(dict(job,search=False,one_step=True,audit_root_public=True),JB)
            public=observed["audit_root_public"]
            assert not observed["search_log"] and public["deck"]==deck
            identity=digest(["p3-decision",entry["id"],step])
            record=dict(id=identity,seed=entry["seed"],entry_id=entry["id"],job=job,step=step,
                        room=entry["room"],encounter=entry["encounter"],phase=stage,turn=m["turn"],
                        public=public,deck=deck,entry_teacher=entry.get("entry_teacher"),
                        routes=chosen["routes"],choice=chosen,
                        menu=dict(m,teachers={name:list(s) for name,s in scores.items()}),
                        natural_policy=teacher,natural_proof=proof)
            proposals.append(record)
            summary[stage]+=1
            break
    save(path,dict(entry=entry,natural_teacher=teacher,natural_fight=f,native_proof=proof,
                   proposals=proposals,summary=summary,timing=timing,elapsed=perf_counter()-t))
    return pin(path),dict(summary)


def one(args):
    return scout(*args)


def entries():
    root_options=read(P2B/"root-plan.json")["roots"]
    accepted=read(P2B/"root-estimates.json")
    lock={q["id"]:q["chosen"]["64"][0] for q in accepted}
    result=[dict(r,entry_teacher=lock[r["id"]]) for r in root_options if r["id"] in lock]
    assert len(result)==len(lock)==84 and len({r["seed"] for r in result})==84
    for e in result:
        assert e["entry_teacher"] in NAMES
        e.pop("conditions")
    return result


def choose_panel(refs):
    all_={}
    rejected=[]
    for ref in refs:
        q=read(checked(ref)[0])
        if not q["proposals"]:
            rejected.append(q["entry"]["id"])
        for p in q["proposals"]:
            all_.setdefault(p["encounter"],[]).append(dict(p,scout_asset=ref))
    assert len(all_)==12
    stages=("early","middle","late")
    used=set()
    panel=[]
    for rank in range(4):
        for i,(enc,rows) in enumerate(sorted(all_.items())):
            preferred=stages[(i+rank)%len(stages)]
            pool=[r for r in rows if r["seed"] not in used]
            if not pool:
                continue
            row=min(pool,key=lambda r:(r["phase"]!=preferred,digest(["p3-enroll",enc,rank,r["id"]])))
            used.add(row["seed"])
            panel.append(dict(row,encounter_rank=rank+1,requested_phase=preferred))
    counts=Counter(r["encounter"] for r in panel)
    assert set(counts)==set(all_) and min(counts.values())>=3,counts
    save(OUT/"diagnosis-options.json",dict(roots=panel,roster=counts,
        phases=Counter(q["phase"] for q in panel),no_group_entries=rejected,
        candidate_rule="J-B anchor; 10% hash-based broad, otherwise competing teacher vote or score and public mechanism",
        ordering="each encounter uses one distinct source before a second; preferred public turn band rotates"))
    print("frozen public C candidates",len(panel),dict(counts),"bands",dict(Counter(q["phase"] for q in panel)),flush=True)


def run():
    plan=runtime.freeze()
    chosen=[next(v for v in plan["historical_entrances"] if v["entry"]["job"]["room"]==room) for room in ("Elite","Boss")]
    runtime.start()
    try:
        book=runtime.LIVE.gate(plan,chosen)
    finally:
        runtime.LIVE.close()
    save(OUT/"teacher-parity.json",book)
    frozen=entries()
    save(OUT/"scout-entries.json",dict(entries=frozen,ranking="2B archived K64 A-fold picks; no new outcomes"))
    refs=[]
    metrics=Counter()
    with ProcessPoolExecutor(WORKERS,initializer=runtime.start) as pool:
        for begin in range(0,len(frozen),WORKERS):
            if time()+30>=cutoff("scout"):
                break
            for ref,stats in pool.map(one,((e,JB,"3a") for e in frozen[begin:begin+WORKERS])):
                refs.append(ref)
                metrics.update(stats)
            save(OUT/"scout-index.json",dict(files=refs,metrics=metrics,count=len(refs)))
    choose_panel(refs)


if __name__=="__main__":
    run()
