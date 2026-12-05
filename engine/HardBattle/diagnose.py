"""Offline diagnostics from realized Hard combat prefixes; no independent Decision panel."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import os
import re
from statistics import mean
import sys
import time

from battle import HIST, history
from hard_paths import ASSET, FAST, OUT, RAW, REPO, ROOMS, bind, clock, delta, key, pinned, read, save, sha

ALTERNATIVE_MARGIN = .25
LABEL_SAMPLES = 4
L1_SAMPLES = 4
CHUNK = 8
DIAG_WORKERS = 10


def blocks(items, n):
    return [items[i:i+n] for i in range(0,len(items),n)]


def parallel(fn, items, workers=DIAG_WORKERS):
    with ThreadPoolExecutor(min(DIAG_WORKERS,workers)) as pool:
        return list(pool.map(fn,items))


def hard_entries():
    panel=read(OUT/"panel.json")
    base=read(OUT/"battle-A32.json")
    assert sha(OUT/"panel.json")==base["panel"]
    raw={}
    for pin in base["files"]:
        for row in read(pinned(pin))["records"]:
            raw[row["seed"],row["offset"]]=row
    return [(entry["job"],raw[key(entry["job"])])
            for room in ROOMS for entry in panel["panels"][room]]


def guarantee(packet):
    if not packet or not packet.get("setup"):
        return None
    middle, draws=packet["bag"]
    discard, reshuffle=packet["shuffle"]
    found=[]
    for g in packet["groups"]:
        count=g["retained"]+g["top"]+g["bottom"]+max(0,g["middle"]+draws-middle)+max(0,g["discard"]+reshuffle-discard)
        if count:
            found.append(dict(card=g["card"],guaranteed=count,cost=g["cost"],legal=g["legal"]))
    return found


def rank_menus(items, runtime, scorer, observed):
    from fv_score import choose
    source=pinned(read(REPO/"experiments/m1-rep-12f/build.json")["executable"])
    def scan(pack):
        log=[]
        def pick(q):
            ends=[opt["end"] for opt in q["c_menu"]]
            values=runtime.base.values(ends,q["deck"])
            chosen=choose(values,ends)
            log.append((q, values, chosen))
            return chosen
        jobs=[dict(q,open=True,search=True,one_step=True,detail=False,transition_limit=32,future_features=True)
              for q in pack]
        start=time.perf_counter()
        played=scorer.exchange(jobs,source,runtime.outer,pick)
        native_elapsed=time.perf_counter()-start
        normal=runtime.run("A",[dict(q,future_features=False) for q in jobs])
        results=[]
        scoring=iter(log)
        for job,w,ref in zip(pack,played,normal,strict=True):
            m,=w["search_log"]
            earlier,=ref["search_log"]
            assert all(m[k]==earlier[k] for k in ("options","has_reference","stats")),(job["seed"],len(job["prefix"]))
            entry=dict(job=job,root_kind=job["room"],generation_ns=m["generation_ns"],menu_size=m["count"])
            if not ("chosen" in m or "score_only" in m):
                results.append(dict(entry,status="no_score_menu"))
                continue
            q,values,chosen=next(scoring)
            assert m.get("chosen",m.get("score_only"))==chosen
            assert values==earlier["night_score"]["values"]
            if not m["has_reference"] or q["c_menu"][chosen]["end"].get("terminal"):
                results.append(dict(entry,status="no_deployable_nonterminal_reference"))
                continue
            eligible=[i for i,b in enumerate(q["c_menu"]) if i!=chosen and not b["end"].get("terminal")]
            if not eligible:
                results.append(dict(entry,status="no_nonterminal_alternative"))
                continue
            rival=max(eligible,key=values.__getitem__)
            picks=[dict(index=i,trace=q["c_menu"][i]["actions"],board=q["c_menu"][i]["end"],
                        packet=q["future_packets"][i],old=values[i]) for i in (chosen,rival)]
            flags=observed(*picks)
            guarantees=[guarantee(r["packet"]) for r in picks]
            results.append(dict(entry,status="pair",plans=picks,deck=q["deck"],d0=values[rival]-values[chosen],
                                flags=flags,guarantee=guarantees))
        assert next(scoring,None) is None
        return results,native_elapsed
    outputs=parallel(scan,blocks(items,16))
    return [item for part,_ in outputs for item in part],sum(t for _,t in outputs)


def paired_labels(items, h, rt, lecturer):
    from rg_produce import realized
    exe=pinned(read(REPO/"experiments/m1-rep-12g/build.json")["executable"]) if lecturer=="U5313" else h.EXE
    assert sha(h.EXE)==read(HIST/"build.json")["executable"]["sha256"]

    def run(pack):
        jobs=[]
        refs=[]
        for case in pack:
            q=case["job"]
            for j in range(LABEL_SAMPLES):
                seed=h.salt("REP12I labels",q["seed"],q["prefix"],j)
                for plan in case["plans"]:
                    jobs.append(dict(q,open=True,one_step=False,detail=False,force=plan["trace"],paired_sample=seed,
                                     search=lecturer=="A32",transition_limit=32,offline_pair=lecturer=="A32"))
                    refs.append(plan)
        start=time.perf_counter()
        def pick(q):
            return h.choose(rt.base.values([x["end"] for x in q["c_menu"]],q["deck"]),[x["end"] for x in q["c_menu"]])
        worlds=h.exchange(jobs,exe,rt.outer,pick) if lecturer=="A32" else h.p.sim(jobs,exe)
        mid=time.perf_counter()
        records=[realized(w,p) for w,p in zip(worlds,refs,strict=True)]
        audit_jobs=[dict(q,force=[],search=False,offline_pair=False,paired_audit=r["native"])
                    for q,r in zip(jobs,records,strict=True) if r["status"]=="verify"]
        proofs=iter(h.p.sim(audit_jobs,exe) if audit_jobs else [])
        for entry in records:
            if entry["status"]!="verify":
                continue
            proof=next(proofs)
            assert proof["status"]=="verified"
            assert all(entry[k]==proof[k] for k in ("hp","win","potions","after","cs","entry"))
            assert entry["action_names"]==proof["actions"]
            entry["status"]="verified"
        assert next(proofs,None) is None
        return records,dict(rollout_worker_s=mid-start,audit_worker_s=time.perf_counter()-mid)
    result=parallel(run,blocks(items,CHUNK))
    flat=[r for rs,_ in result for r in rs]
    for ix,case in enumerate(items):
        cells=flat[ix*LABEL_SAMPLES*2:(ix+1)*LABEL_SAMPLES*2]
        assert len(cells)==LABEL_SAMPLES*2
        pairs=[cells[i:i+2] for i in range(0,len(cells),2)]
        teacher=dict(samples=pairs,gain=None)
        if all(r["status"]=="verified" for r in cells):
            teacher["gain"]=mean(b["hp"]-a["hp"] for a,b in pairs)
        case.setdefault("labels",{})[lecturer]=teacher
    return dict(sum((Counter(t) for _,t in result),Counter()))


def single_probe(items,h,rt):
    from revised_probe import ProbeJudge
    executable=pinned(rt.assets["p10"])
    def run(group):
        requests=[]
        def pick(q):
            requests.append(q)
            ends=[x["end"] for x in q["c_menu"]]
            return h.choose(rt.base.values(ends,q["deck"]),ends)
        jobs=[dict(c["job"],open=True,search=True,probe=True,transition_limit=32,one_step=True,detail=False)
              for c in group]
        worlds=h.exchange(jobs,executable,rt.outer,pick)
        candidates=iter(requests)
        results=[]
        for case,w in zip(group,worlds,strict=True):
            m,=w["search_log"]
            info=dict(status="menu_or_packet_missing",generation_ns=m["generation_ns"])
            if not ("chosen" in m or "score_only" in m):
                results.append(info)
                continue
            q=next(candidates)
            packet=q.get("approx_packets")
            options=q["c_menu"]
            assert options==m["options"]
            indices=[]
            for plan in case["plans"]:
                matches=[i for i,o in enumerate(options)
                         if o["end"]==plan["board"] and o["actions"]==plan["trace"]]
                if len(matches)==1:
                    indices+=matches
            if packet is not None and len(indices)==2:
                judge=ProbeJudge(rt.base,1.,True)
                t=time.perf_counter_ns()
                judge(dict(q,c_menu=[options[i] for i in indices],approx_packets=[packet[i] for i in indices]))
                z,=judge.rows
                info.update(status="verified" if all(v is not None for v in z["details"]) else "missing_approx",
                            cost=z["cost"],extra_score_ns=time.perf_counter_ns()-t,raw=z["raw"],probe=z["probe"],
                            details=z["details"])
                if info["status"]=="verified":
                    info["da"]=z["probe"][1]-z["probe"][0]
            results.append(info)
        assert next(candidates,None) is None
        return results
    return [r for batch in parallel(run,blocks(items,12)) for r in batch]


def multi(items,h,rt):
    # Outcome of the original natural draw is revealed only by running the candidate.
    # At the next public decision, perform frozen deterministic A32 open search.
    proof=pinned(rt.assets["greedy"])
    def run(group):
        cases=[]
        for x in group:
            for plan in x["plans"]:
                q=x["job"]
                cases.append((q,plan,dict(q,open=True,one_step=True,
                          prefix=q["prefix"]+plan["trace"],force=[],witness=True)))
        results=rt.run("A",[j for _,_,j in cases],collect=True)
        records=[]
        for (q,plan,j),world in zip(cases,results,strict=True):
            if not world["search_log"]:
                records.append(dict(status=world["status"]))
                continue
            m,=world["search_log"]
            wins=[x["actions"] for x in m["options"] if x["end"].get("terminal") and x["end"]["hp"]>0]
            # Record actual positive-HP terminal routes and independently replay one per root.
            first=min(wins,key=len) if wins else None
            b=world["rows"][0]["board"] if world.get("rows") else None
            eligible_round=b is not None and b["round"]==plan["board"]["round"]
            records.append(dict(status="decision" if eligible_round else "different_round",shortest=first,
                                found=len(wins),board=b,all_single=any(len(w)==1 for w in wins)))
        verify=[dict(q,one_step=False,open=True,search=False,force=plan["trace"]+r["shortest"])
                for (q,plan,j),r in zip(cases,records,strict=True)
                if r.get("shortest") and r["status"]=="decision"]
        native=h.p.sim(verify,proof) if verify else []
        for q,w in zip(verify,native,strict=True):
            f,=w["settled"]
            assert f["win"] and [v[1] for v in f["actions"]]==q["force"]
        return records
    outputs=parallel(run,blocks(items,CHUNK))
    flat=[r for batch in outputs for r in batch]
    for i,c in enumerate(items):
        c["combination"]=flat[2*i:2*i+2]


def eel(h,rt):
    pin=read(FAST/"physical-review-index.json")
    chosen=next(x for x in pin["scenes"] if x["seed"]==4294200065)
    origin=ASSET/"experiment-logs/infra-fast-1/first/public-review"/chosen["file"]
    assert sha(origin)==chosen["sha256"]
    historical=read(origin)
    a=historical["base_world"]
    q=historical["job"]
    physical=[row[1] for row in a["settled"][0]["actions"]]
    index=next(i for i,row in enumerate(a["rows"]) if i>18 and row["board"]["round"]==6)
    route=physical[index:]
    assert len(route)==3
    request=dict(q,open=True,search=False,witness=True,force=physical)
    w,=h.p.sim([request],pinned(rt.assets["greedy"]))
    f,=w["settled"]
    assert f==a["settled"][0] and w["rows"][index]["board"]==a["rows"][index]["board"]
    c=a["rows"][index]["board"]
    before=next(b for step,b in f["cs"] if step==index-1)
    pool=sum(n for _,n in before["bag"])
    assert pool==3 and not before["top"] and not before["bottom"]
    guaranteed=Counter({card["kind"]:n for card,n in before["bag"]})
    assert guaranteed=={"Rebound":1,"Stomp":1,"StrikeIronclad":1}
    steps=[]
    for i in range(index,index+3):
        row=w["rows"][i]
        board=row["board"]
        steps.append(dict(step=i,action=route[i-index],binding=row["full_menu"][route[i-index]],
                          energy=board["energy"],enemy_hp=board["enemies"][0]["hp"],
                          hand=[(c["kind"],c["cost"]) for c in board["hand"]]))
    last=w["rows"][index+2]
    stomp,=[i for i,binding in enumerate(last["full_menu"])
            if binding.startswith("PlayCard") and
            last["board"]["hand"][int(re.search(r"hand_idx: (\d+)",binding)[1])]["kind"]=="Stomp"]
    alternate=physical[:index+2]+[stomp]
    assert alternate!=physical
    alt,=h.p.sim([dict(request,force=alternate)],pinned(rt.assets["greedy"]))
    settlement,=alt["settled"]
    assert [r[1] for r in settlement["actions"]]==alternate
    assert settlement["win"] and settlement["hp"]==f["hp"]
    assert alt["rows"][:index+2]==w["rows"][:index+2]
    return dict(source=bind(origin),before=before,drawn_hand=c["hand"],draw_count=len(c["hand"]),
                guaranteed=dict(guaranteed),actions=steps,win=f["win"],hp=f["hp"],
                alternate=dict(third_native=stomp,binding=last["full_menu"][stomp],terminal_hp=settlement["hp"],
                               physical=alternate,proof_hash=alt["hash"]))


def main():
    h=history()
    import future_probe as f
    import rg_produce
    h.RAW=h.p.native.LOG=h.p.wire.LOG=RAW
    f.parallel=parallel
    rt=h.Runtime()
    if "--eel" in sys.argv or not (OUT/"eel.json").exists():
        save(OUT/"eel.json",eel(h,rt))
    if "--eel" in sys.argv:
        return
    cutoff=datetime.fromisoformat(os.environ["HARD_RESEARCH_END"]).timestamp()
    start=clock()
    entries=hard_entries()
    # Same common development panel. Optimize no thresholds on labels. Use a
    # single seed-hashed physical observation per battle and seal ordering.
    source=[]
    for q,row in entries:
        if not row["actions"]:
            continue
        idx=h.salt("hard diagnostic step",key(q))%min(len(row["actions"]),12)
        source.append(dict(q,prefix=q["prefix"]+row["actions"][:idx]))
    selections={}
    for room in ROOMS:
        ordered=sorted((q for q in source if q["room"]==room),key=lambda q:h.salt("hard diagnostic order",key(q)))
        selections[room]=ordered[:320]
    save(OUT/"diagnostic-policy.json",dict(panel=sha(OUT/"panel.json"),pilot=8,max_per_room=128,
         leading_roots_per_room=320,label_samples=LABEL_SAMPLES,l1_samples=L1_SAMPLES,margin=ALTERNATIVE_MARGIN,
         order="one hashed first-12 physical decision per fight; 320 roots per room by independent key; first deployable two nonterminal per room",
         thresholds="historic 0.25 HP",source="A32 physical prefixes"))
    scan=OUT/"diagnostic-scan.json"
    if scan.exists():
        scanned=read(scan)
        assert scanned["policy"]==sha(OUT/"diagnostic-policy.json")
        menu=read(pinned(scanned["inventory"]))
    else:
        menu_start=clock()
        menu,worker_s=rank_menus([q for room in ROOMS for q in selections[room]],rt,h,f.observed)
        path=RAW/"diagnostics"/"menus.json.gz"
        save(path,menu)
        scanned=dict(policy=sha(OUT/"diagnostic-policy.json"),inventory=bind(path),
                     menu_cost=delta(menu_start,clock()),menu_worker_s=worker_s)
        save(scan,scanned)
    valid={r:[x for x in menu if x["root_kind"]==r and x["status"]=="pair"] for r in ROOMS}
    assert all(len(x)>=16 for x in valid.values())
    print("Eligible diagnostic menus",{r:len(x) for r,x in valid.items()},flush=True)
    def measure(items):
        t=clock()
        result={}
        for arm in ("U5313","A32"):
            result[arm]=paired_labels(items,h,rt,arm)
        before_trial=clock()
        rows=single_probe(items,h,rt)
        after_trial=clock()
        for case,trial in zip(items,rows,strict=True):
            case["trial"]=trial
        result["trial"]=dict(delta(before_trial,after_trial),
            native_worker_s=sum(z["generation_ns"] for z in rows)/1e9,
            score_worker_s=sum(z.get("extra_score_ns",0) for z in rows)/1e9,
            attempts=sum(z.get("cost",{}).get("attempts",0) for z in rows))
        next_values,l1_cost=f.next_values(items,L1_SAMPLES)
        for case,values in zip(items,next_values,strict=True):
            case["L1"]=values
        multi(items,h,rt)
        return dict(delta(t,clock()),**result,l1_cost=l1_cost)
    seal=OUT/"diagnostic-seal.json"
    if seal.exists():
        receipt=read(seal)
        assert receipt["inventory"]==scanned["inventory"]
        target=receipt["selected_per_room"]
        pilot_cost=receipt["pilot_cost"]
    else:
        pilot=[x for room in ROOMS for x in valid[room][:8]]
        pilot_cost=measure(pilot)
        pilot_path=RAW/"diagnostics"/"pilot.json.gz"
        save(pilot_path,pilot)
        remaining=cutoff-time.time()-60
        # Reserve twice the observed stage time and avoid changing scope from outcomes.
        target=min(128,*(len(x)-8 for x in valid.values()),int(max(0,remaining)/(max(pilot_cost["wall"],1)*2)*8))
        target=(target//8)*8
        save(seal,dict(panel=sha(OUT/"panel.json"),selected_per_room=target,available={r:len(v) for r,v in valid.items()},
             pilot=bind(pilot_path),pilot_cost=pilot_cost,**scanned,
             rule="choose before reading measured main labels, budget only from pilot wall time"))
    progress=OUT/"diagnostic.json"
    previous=read(progress) if progress.exists() else dict(finished=[],costs=[])
    finished=previous["finished"]
    costs=previous["costs"]
    print("Frozen pairs per room",target,flush=True)
    if target:
        for ix in range(16*len(finished),target,16):
            if time.time()+max(25,pilot_cost["wall"]*3.5)>=cutoff:
                break
            items=[x for room in ROOMS for x in valid[room][8+ix:8+min(target,ix+16)]]
            cost=measure(items)
            b=RAW/"diagnostics"/f"pairs-{ix:03}.json.gz"
            save(b,items)
            finished.append(bind(b))
            costs.append(cost)
            save(OUT/"diagnostic.json",dict(finished=finished,costs=costs,wall=delta(start,clock())))
            print("Diagnostic complete",sum(len(read(ASSET/f["path"])) for f in finished),flush=True)
    save(OUT/"diagnostic.json",dict(finished=finished,costs=costs,wall=delta(start,clock())))

if __name__=="__main__":
    main()
