"""Produce the selected P or E label contract on independent matched C pairs."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from time import perf_counter,time
import traceback

import loop1_source
import night_portfolio_runtime as runtime
import pipeline
from night_portfolio_paths import B, JB, NAMES, OUT, P2A, P2B, RAW, ROOMS, WORKERS, checked, cutoff, digest, keys, pin, read, save
from night_portfolio_scout import scout
from night_portfolio_trials import collect, entrance_tasks, matrices, scores, tasks
from shared_paths import PINS, pinned

FIRST=4255100000
SOURCE_COUNT=3072
SOURCE_BLOCKS=3
ROOM_SCHEDULE=("Ordinary","Elite","Boss","Elite","Boss")
WAVE=20


def source_contract(block):
    start=FIRST+block*SOURCE_COUNT
    p=read(P2B/"source-contract.json")
    q=read(P2A/"source-contract.json")
    intervals={tuple(x) for x in p["isolation"]["ranges"]}
    intervals.update(((p["start"],p["count"]),(q["start"],q["count"])))
    assert all(not (a<FIRST+SOURCE_COUNT*SOURCE_BLOCKS and FIRST<a+n) for a,n in intervals)
    diagnosis={r["seed"] for r in read(OUT/"scout-entries.json")["entries"]}
    assert all(not FIRST<=seed<FIRST+SOURCE_COUNT*SOURCE_BLOCKS for seed in diagnosis)
    refs={k:PINS[k] for k in ("greedy","combat","card_rewards","outside","outside_metadata")}
    for v in refs.values():
        pinned(v)
    return dict(first=start,worlds=SOURCE_COUNT,capacity_range=[FIRST,SOURCE_COUNT*SOURCE_BLOCKS],exclude=sorted(intervals),diagnosis_sources=len(diagnosis),
                isolation_meta=p["isolation"],entry_policy=refs,
                quota={r:ROOM_SCHEDULE.count(r)/len(ROOM_SCHEDULE) for r in ROOMS},
                root_selection="frozen hash source order; 80% phase-directed representative, 20% teacher-disagreement priority")


def sources(block):
    first=FIRST+block*SOURCE_COUNT
    dest=OUT/f"training-roster-{block:02}.json"
    if dest.exists():
        ref=read(dest)["roster"]
        return read(checked(ref)[0])["entries"]
    scope=source_contract(block)
    save(OUT/f"training-source-contract-{block:02}.json",scope)
    loop1_source.RAW=pipeline.RAW=pipeline.p.native.LOG=pipeline.p.wire.LOG=RAW/"3b"
    t=perf_counter()
    refs=[]
    counters=Counter()
    with ThreadPoolExecutor(12) as ex:
        for start in range(first,first+SOURCE_COUNT,128):
            if time()+120>=cutoff("production"):
                break
            for ref,rooms in ex.map(loop1_source.block,range(start,min(start+128,first+SOURCE_COUNT),8)):
                refs.append(ref)
                counters.update(rooms)
            save(OUT/f"training-source-index-{block:02}.json",dict(files=refs,counts=counters,elapsed=perf_counter()-t))
    possible={r:[] for r in ROOMS}
    worlds=Counter()
    for ref in refs:
        data=read(checked(ref)[0])
        for i,(w,verify) in enumerate(zip(data["worlds"],data["proof"],strict=True)):
            seed=w["world"]
            assert seed==verify["world"] and first<=seed<first+SOURCE_COUNT
            worlds[w["status"]]+=1
            for j,f in enumerate(w["settled"]):
                offset=f["entry_step"]
                room=f["room"] if f["room"] in ("Boss","Elite") else "Ordinary"
                job=pipeline.p.full(seed,task="C",prefix=w["tape"][:offset],floor=f["floor"],act=1,enc=f["enc"],
                                     room=f["room"],boss=f["boss"],pct=0,measure_prefix=True)
                entry_id=digest(["p3-train-entry",seed,job["prefix"]])
                deck=[w["cards"][v] for v in f["deck"]]
                token=dict(id=entry_id,seed=seed,room=room,encounter=f["enc"],job=job,hp=f["entry"],before=f["before"],
                           deck=deck,source=ref,world_index=i,fight_index=j)
                possible[room].append(token)
    for room in ROOMS:
        possible[room].sort(key=lambda r:digest(["p3-train-source-order",room,r["id"]]))
    used=set()
    pointers=Counter()
    entries=[]
    for room in ROOM_SCHEDULE*SOURCE_COUNT:
        items=possible[room]
        k=pointers[room]
        while k<len(items) and items[k]["seed"] in used:
            k+=1
        if k==len(items):
            break
        token=items[k]
        entries.append(dict(token,source_rank=len(entries)))
        used.add(token["seed"])
        pointers[room]=k+1
    assert len(entries)==len(used) and len(entries)>=100
    artifact=RAW/"3b"/f"training-roster-{block:02}.json.gz"
    save(artifact,dict(entries=entries,source=scope))
    save(dest,dict(roster=pin(artifact),count=len(entries),counts=Counter(e["room"] for e in entries),
                    source_worlds=len(refs)*8,source_status=worlds,elapsed=perf_counter()-t))
    print("3B prospectively enrolled",len(entries),dict(Counter(r["room"] for r in entries)),flush=True)
    return entries


def public_entry(e):
    w,_,_=runtime.LIVE.play(dict(e["job"],search=False,one_step=True,audit_root_public=True),JB)
    q=w["audit_root_public"]
    board=q["board"]
    assert q["deck"]==e["deck"] and board["hp"]==e["hp"]
    pending=board["choice"] or {}
    revealed_choice=(board["phase"]=="PlayerTurnStart" and pending.get("kind")=="DiscardFromHandAndDraw"
                     and bool(board["hand"]) and bool(q["menu"]))
    normal=board["round"]==1 and (board["phase"]=="PlayerPlayPhase" or revealed_choice)
    issue=None if normal else [board["round"],board["phase"],pending.get("kind")]
    return dict(e,public=q,entry_gate=issue)


def scout_worker(task):
    return scout(*task)


def choose_root(data,entry,teacher):
    proposals=data["proposals"]
    if not proposals:
        return None
    band=("early","middle","late")[int(digest(["p3-train-stage",entry["id"]])[:8],16)%3]
    target=int(digest(["p3-train-diversity",entry["id"]])[:8],16)%5==0
    def priority(root):
        disagrees=root["choice"]["mode"]=="teacher_disagreement"
        return (target and not disagrees,root["phase"]!=band,digest(["p3-train-state",root["id"]]))
    root=min(proposals,key=priority)
    return dict(root,entry_teacher=teacher,preferred_stage=band,root_selection="disagreement" if target else "representative")


def update_job_state(book,ref,summary):
    book["statuses"].update(summary["counts"])
    for status,n in summary["counts"].items():
        if status in ("unverified:Truncated","unverified:Unresolved") and n:
            book["truncations"].setdefault(summary["teacher"],set()).add(summary["root"])


def run_jobs(pool,jobs,book,cutoff_s):
    refs,status=collect(pool,jobs,cutoff_s,advance=lambda r,s:update_job_state(book,r,s))
    if status["fatal"]:
        book["fatal"]=status["fatal"]
    repeated={name:sorted(hits) for name,hits in book["truncations"].items() if len(hits)>=2}
    if repeated:
        book["fatal"].update(systemic_termination=repeated)
    return refs,status


def teacher_value(frames,root,route,fold,name,keys):
    rows=scores(frames,root,route,fold,name,keys)
    if rows is None:
        return None
    return sum(r[0] for r in rows)/len(rows)


def prepare_wave(pool,entries,branch,wave,book,stop):
    t=perf_counter()
    status={}
    artifacts={}
    entrance=[]
    if branch["path"]=="E":
        selected=list(pool.map(public_entry,entries))
        work=[]
        for root in selected:
            if root["entry_gate"] is not None:
                continue
            sample=keys(root["id"],"3b-entry-selection",64)
            work.extend(entrance_tasks("3b",root,sample))
        refs,m=run_jobs(pool,work,book,stop)
        artifacts["entry"]=refs
        status["entry"]=m
        if book["fatal"]:
            return dict(number=wave,artifacts=artifacts,status=status,groups=[],fatal=dict(book["fatal"]))
        frames,_,_=matrices(refs)
        for root in selected:
            if root["entry_gate"] is not None:
                entrance.append(dict(entry=root["id"],means=None,selected=None,public_gate=root["entry_gate"]))
                continue
            sample=keys(root["id"],"3b-entry-selection",64)
            values=[teacher_value(frames,root,dict(id="entrance"),"entry",m,sample) for m in NAMES]
            if None in values:
                entrance.append(dict(entry=root["id"],means=None,selected=None))
                continue
            name=NAMES[max(range(len(values)),key=values.__getitem__)]
            entrance.append(dict(entry=root["id"],means=values,selected=name))
    else:
        entrance=[dict(entry=e["id"],means=None,selected=JB) for e in entries]
    # Branch E freezes the entrance teacher before natural unsampled play.
    init=RAW/"3b"/"waves"/f"{wave:05}-entry.json.gz"
    record=dict(entrances=entrance,branch=branch,entry_trials=artifacts.get("entry",[]))
    if init.exists():
        assert read(init)==record
    else:
        save(init,record)
    artifacts["entry_decisions"]=[pin(init)]
    ready=[(e,d["selected"],"3b") for e,d in zip(entries,entrance,strict=True) if d["selected"]]
    groups=[]
    prospects=[]
    reject={}
    try:
        for arg,(ref,_) in zip(ready,pool.map(scout_worker,ready),strict=True):
            data=read(checked(ref)[0])
            e,name,_=arg
            prospects.append(ref)
            g=choose_root(data,e,name)
            if g is None:
                reject[e["id"]]="no legal differentiated C pair"
                continue
            a=keys(g["id"],"3b-C-selection",branch["selection"])
            b=keys(g["id"],"3b-C-label",32)
            assert set(a).isdisjoint(b)
            groups.append(dict(g,scout_asset=ref,selection_keys=a,holdout_keys=b))
    except Exception:
        book["fatal"]["natural"]=traceback.format_exc()
    artifacts["scout"]=prospects
    case_path=RAW/"3b"/"waves"/f"{wave:05}-frozen-candidates.json.gz"
    case_record=dict(roots=groups,reject=reject,entry_decisions=pin(init))
    if case_path.exists():
        assert read(case_path)==case_record
    else:
        save(case_path,case_record)
    artifacts["frozen_candidates"]=[pin(case_path)]
    if book["fatal"]:
        return dict(number=wave,artifacts=artifacts,status=status,groups=[],fatal=dict(book["fatal"]))
    terminal_jobs=[]
    for r in groups:
        terminal_jobs.extend(tasks("3b",r,"terminal",r["holdout_keys"]))
    terminal_refs,m=run_jobs(pool,terminal_jobs,book,stop)
    artifacts["terminal"]=terminal_refs
    status["terminal"]=m
    chosen={}
    if branch["path"]=="P" and not book["fatal"]:
        jobs=[]
        for r in groups:
            jobs.extend(tasks("3b",r,"A",r["selection_keys"]))
        refs,m=run_jobs(pool,jobs,book,stop)
        artifacts["A"]=refs
        status["A"]=m
        frames,_,_=matrices(terminal_refs+refs)
        for root in groups:
            models=[]
            means=[]
            for route in root["routes"]:
                values=[teacher_value(frames,root,route,"A",name,root["selection_keys"]) for name in NAMES]
                means.append(values)
                models.append(None if None in values else NAMES[max(range(len(values)),key=values.__getitem__)])
            chosen[root["id"]]=dict(teachers=models,means=means)
    elif branch["path"]=="E":
        chosen={r["id"]:dict(teachers=[r["entry_teacher"]]*2,means=None) for r in groups}
    selected_path=RAW/"3b"/"waves"/f"{wave:05}-selected-teachers.json.gz"
    if chosen:
        if selected_path.exists():
            assert read(selected_path)==chosen
        else:
            save(selected_path,chosen)
        artifacts["selected_teachers"]=[pin(selected_path)]
    done=[]
    actual_labels=[]
    if not book["fatal"]:
        jobs=[]
        for root in groups:
            cfg=chosen.get(root["id"])
            if cfg is None or any(v is None for v in cfg["teachers"]):
                reject[root["id"]]="selection coverage incomplete"
                continue
            teachers=[tuple(dict.fromkeys((JB,B,name))) for name in cfg["teachers"]]
            jobs.extend(tasks("3b",root,"B",root["holdout_keys"],teachers=teachers))
        refs,m=run_jobs(pool,jobs,book,stop)
        artifacts["B"]=refs
        status["B"]=m
        frames,_,_=matrices(terminal_refs+refs)
        for root in groups:
            cfg=chosen.get(root["id"])
            if cfg is None or any(v is None for v in cfg["teachers"]):
                continue
            label=[]
            for route,name in zip(root["routes"],cfg["teachers"],strict=True):
                y=[scores(frames,root,route,"B",m,root["holdout_keys"]) for m in (JB,B,name)]
                if any(s is None for s in y):
                    break
                label.append(dict(endpoint=route["endpoint"],teacher=name,values=[[z[0] for z in x] for x in y],
                                  chosen_route=route["path"]))
            if len(label)!=2:
                reject[root["id"]]="label coverage incomplete"
                continue
            done.append(root)
            actual_labels.append(dict(id=root["id"],seed=root["seed"],room=root["room"],encounter=root["encounter"],
                    phase=root["phase"],deck=root["deck"],entry_teacher=root["entry_teacher"],
                    selected=cfg,labels=label,holdout_keys=root["holdout_keys"],scout_asset=root["scout_asset"]))
    if actual_labels:
        path=RAW/"3b"/"wave-labels"/f"{wave:05}.json.gz"
        save(path,dict(branch=branch["path"],roots=actual_labels))
        artifacts["labels"]=[pin(path)]
    return dict(number=wave,entrances=len(entries),requested_roots=len(groups),accepted=len(done),
                coverage=Counter(r["room"] for r in done),phases=Counter(r["phase"] for r in done),
                artifacts=artifacts,status=status,rejected=reject,wall=perf_counter()-t,fatal=dict(book["fatal"]))


def run():
    start=perf_counter()
    branch=read(OUT/"branch.json")
    if branch["path"] not in ("P","E"):
        return
    output=OUT/"training-production.json"
    prior=read(output) if output.exists() else {}
    if prior:
        assert prior["branch"]==branch
        if prior["fatal"]:
            print("native stop receipt retained; no further production",flush=True)
            return
    trace=prior.get("waves",[])
    book=dict(statuses=Counter(prior.get("accepted_status",{})),
              truncations={k:set(v) for k,v in prior.get("truncations",{}).items()},fatal={})
    for w in trace:
        for key,phase in w["status"].items():
            if any(s in phase["counts"] for s in ("unverified:Truncated","unverified:Unresolved")):
                for ref in w["artifacts"].get(key,[]):
                    q=read(checked(ref)[0])
                    update_job_state(dict(book,statuses=Counter()),ref,q["summary"])
    end=cutoff("production")-80.
    attempted=sum(w.get("entrances",0) for w in trace)
    frozen_sources=0
    with ProcessPoolExecutor(WORKERS,initializer=runtime.start) as pool:
        for block in range(SOURCE_BLOCKS):
            if time()+900>=end or book["fatal"]:
                break
            enrollment=sources(block)
            previous_sources=frozen_sources
            frozen_sources+=len(enrollment)
            offset=max(0,attempted-previous_sources)
            for i in range(offset,len(enrollment),WAVE):
                window=240 if not trace else max(110,min(900,max(r["wall"] for r in trace[-4:])*.65))
                if time()+window>=end:
                    break
                prospect=enrollment[i:i+WAVE]
                result=prepare_wave(pool,prospect,branch,len(trace),book,end)
                trace.append(result)
                attempted+=len(prospect)
                count=sum(w.get("accepted",0) for w in trace)
                statuses=Counter()
                for w in trace:
                    statuses.update(w.get("coverage",{}))
                save(output,dict(branch=branch,completed=count,coverage=statuses,waves=trace,
                     accepted_status=book["statuses"],source_blocks=block+1,attempted_entries=attempted,
                     pending_entrances=frozen_sources-attempted,wall=prior.get("wall",0)+perf_counter()-start,
                     truncations={k:sorted(v) for k,v in book["truncations"].items()},fatal=dict(book["fatal"])))
                print("3B",len(trace),"valid roots",count,dict(statuses),"wave s",round(result.get("wall",0),1),flush=True)
                if book["fatal"]:
                    break
    if not output.exists():
        save(output,dict(branch=branch,completed=0,coverage={},waves=[],wall=perf_counter()-start,fatal=dict(book["fatal"])))


if __name__=="__main__":
    run()
