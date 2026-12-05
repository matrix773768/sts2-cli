"""Run compact fixed-budget combat and verify every realized settlement independently."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import multiprocessing as mp
import queue
import time
import traceback

from learn_paths import ASSET,FAST,HARD,OUT,PINS,RAW,ROOMS,bind,clock,delta,pinned,read,save,sha


def worker(budget, weight, tasks, done, shadows):
    from battle import force_replay, result
    from pipeline import Lane,Native,digest,p,selected
    import pipeline
    pipeline.RAW=p.native.LOG=p.wire.LOG=RAW
    proof=pinned(PINS["greedy"])
    cap=int(budget[1:])
    pin=read(FAST/"build-compact.json")["A32" if budget=="A32" else "O64"]
    assert sha(ASSET/pin["binary"])==pin["sha256"]
    model=None
    if weight:
        model=p.torch.load(pinned(weight),map_location="cpu",weights_only=False)["model"]

    def each_lane():
        lane=Lane(budget,"compact")
        if model is not None:
            lane.sc.model.load_state_dict(model)
        old=p.value() if shadows else None
        worker=Native(lane.exe,True)
        try:
            while True:
                unit=tasks.get()
                if unit is None:
                    return
                path,stamp,entries=unit
                try:
                    jobs=[e["job"] for e in entries]
                    played=[]
                    extra=[]
                    collected=[]
                    start=time.perf_counter()
                    for q in jobs:
                        lane.clock=Counter()
                        decks=[]
                        def score(query):
                            if shadows:
                                decks.append(query["deck"])
                            return lane.score(query)
                        w,menus,_=worker.run(dict(q,open=True,search=True,transition_limit=cap),
                                             score,lane.outer,lane.clock)
                        assert all(m["stats"]["steps"]<=cap for m in w["search_log"])
                        played.append(w)
                        extra.append(dict(scores=digest([(ans,vs) for _,ans,vs in menus]),clock=dict(lane.clock)))
                        collected.append(list(zip(menus,decks,strict=True)) if shadows else None)
                    after_play=time.perf_counter()
                    live=[i for i,w in enumerate(played) if len(w["settled"])==1]
                    assert all(len(w["settled"])<=1 for w in played)
                    audited=force_replay(p,proof,[jobs[i] for i in live],[played[i] for i in live]) if live else []
                    after_audit=time.perf_counter()
                    by_i=dict(zip(live,audited,strict=True))
                    output=[]
                    probe_s=0.
                    for i,(e,w,menu,z) in enumerate(zip(entries,played,collected,extra,strict=True)):
                        q=e["job"]
                        if i not in by_i:
                            output.append(dict(seed=q["seed"],offset=len(q["prefix"]),room=q["room"],enc=q["enc"],
                                       entry=e["entry"],verified=False,status=w["status"],tape=w["tape"],
                                       hash=w["hash"],native_steps=w["steps"]))
                            continue
                        stat=Counter()
                        stat["all_candidates"]=sum(m["count"] for m in w["search_log"])
                        stat["all_menus"]=len(w["search_log"])
                        if old:
                            t=time.perf_counter()
                            observations=iter(menu)
                            for m in w["search_log"]:
                                if not ("chosen" in m or "score_only" in m):
                                    continue
                                (opts,ans,_),observed_deck=next(observations)
                                if "chosen" not in m:
                                    continue
                                ends=[o["end"] for o in opts]
                                values=old.values(ends,observed_deck)
                                original=selected(values,ends)
                                stat.update(shadow_queries=1,choice_flip=int(original!=ans),
                                            first_action_flip=int(opts[original]["actions"][0]!=opts[ans]["actions"][0]))
                            assert next(observations,None) is None
                            probe_s+=time.perf_counter()-t
                        output.append(dict(result(e,w,by_i[i],z),deck=e["deck"],status=w["status"],menus=dict(stat)))
                    save(path,dict(identity=stamp,records=output,play_worker_s=after_play-start,
                                           audit_worker_s=after_audit-after_play,shadow_worker_s=probe_s))
                    done.put(("ok",bind(path)))
                except BaseException:
                    done.put(("bad",traceback.format_exc()))
                    raise
        finally:
            worker.close()
    with ThreadPoolExecutor(2) as pool:
        jobs=[pool.submit(each_lane) for _ in range(2)]
        for j in jobs:
            j.result()


def pool_run(directory,stamp,entries,budget,weight=None,shadows=False,processes=8):
    ctx=mp.get_context("spawn")
    tasks,done=ctx.Queue(),ctx.Queue()
    procs=[]
    finished=False
    wave=[]
    expected_files=[]
    for i in range(0,len(entries),8):
        path=directory/f"{i//8:05}.json.gz"
        subset=entries[i:i+8]
        if path.exists():
            existing=read(path)
            assert existing["identity"]==stamp
            assert [(r["seed"],r["offset"]) for r in existing["records"]]==[
                (r["job"]["seed"],len(r["job"]["prefix"])) for r in subset]
            expected_files.append(bind(path))
        else:
            wave.append((path,stamp,subset))
    start=clock()
    try:
        if wave:
            processes=min(processes,len(wave))
            for _ in range(processes):
                proc=ctx.Process(target=worker,args=(budget,weight,tasks,done,shadows))
                proc.start()
                procs.append(proc)
            for item in wave:
                tasks.put(item)
            count=0
            while count<len(wave):
                try:
                    status,message=done.get(timeout=4)
                except queue.Empty:
                    if any(p.exitcode is not None for p in procs):
                        raise RuntimeError([p.exitcode for p in procs])
                    continue
                if status=="bad":
                    raise RuntimeError(message)
                expected_files.append(message)
                count+=1
                if count%64==0:
                    print(directory.name,"shards",count,"/",len(wave),flush=True)
            for _ in range(2*processes):
                tasks.put(None)
            for p in procs:
                p.join()
            assert all(p.exitcode==0 for p in procs)
        finished=True
    finally:
        for p in procs:
            if p.is_alive():
                p.terminate()
                p.join()
        if not finished:
            # On spawn failure there are no readers for buffered requests.
            tasks.cancel_join_thread()
        tasks.close()
        done.close()
    elapsed=delta(start,clock())
    assert len(expected_files)==(len(entries)+7)//8
    return sorted(expected_files,key=lambda p:p["path"]),dict(elapsed,processed_this_job=sum(len(z) for _,_,z in wave),
           process_count=processes,lanes=2*processes)


def new_entries(stage):
    from pipeline import p
    import gzip
    import orjson
    param=OUT/f"{stage}-panel.json.gz"
    frozen=read(param)
    ordered=sorted((r for a in frozen["panels"].values() for r in a),key=lambda r:(r["source"],r["seed"],r["offset"]))
    current=-1
    group=None
    out=[]
    for row in ordered:
        if row["source"]!=current:
            current=row["source"]
            candidate=pinned(frozen["sources"][current])
            group=orjson.loads(gzip.decompress(candidate.read_bytes()))
        w=group["worlds"][row["world_index"]]
        f=w["settled"][row["fight_index"]]
        assert (w["world"],f["entry_step"])==(row["seed"],row["offset"])
        q=p.full(w["world"],task="C",prefix=w["tape"][:f["entry_step"]],floor=f["floor"],act=1,enc=f["enc"],
                 room=f["room"],boss=f["boss"],pct=0,measure_prefix=True)
        out.append(dict(job=q,entry=f["entry"],before=f["before"],deck=[w["cards"][k] for k in f["deck"]]))
    return out,sha(param)


def dev_entries(stage,room_size=None):
    param=HARD/("panel.json" if stage=="Hard" else "natural-panel.json")
    panels=read(param)["panels"]
    if stage=="Hard":
        entries=[r for pair in zip(*(panels[k][:room_size] for k in ROOMS),strict=True) for r in pair]
    else:
        entries=panels["Natural"]
    return entries,sha(param)
