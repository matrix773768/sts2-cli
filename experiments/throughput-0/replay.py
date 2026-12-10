"""Replay certified Rank-1 rows and keep FULL verification on every arm."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
import gzip
import hashlib
import os
import shutil
import time

from entry import ROOT, RANK1, POLICY, sha, pin, open_pin, output, read, save
import rank_native
from rank_native import Standard
from native22 import p
from official20 import ARM
from batch_client import compact

LAB=None
SAMPLES=None
TRAFFIC=None
EVENT=None
OFFERS=None
FOCUS=None
SYNC=None
PROFILE=None

def panel():
    manifest=RANK1/"confirm-v1/result.json"
    plan=read(RANK1/"plan-v1/plan.json")
    cohorts=defaultdict(list)
    for ref in read(manifest)["accepted"]:
        if not ref["valid"]:
            continue
        row=read(open_pin(ref["menu"]))
        act=row["menu"]["act"]
        for tier in ("N","E","Boss"):
            choices=[c for c in row["scenarios"] if c["scenario"]["tier"]==tier]
            if not choices:
                continue
            key=int(hashlib.sha256(f'throughput-v1/{ref["index"]}/{tier}'.encode()).hexdigest()[:8],16)
            mapped=choices[key%len(choices)]
            i=key//len(choices)%4
            expected=mapped["options"][i]
            cohorts[act,tier].append(dict(act=act,tier=tier,option=i,menu=row["menu"],
                    source=row["root"]["alternatives"][i],scenario=mapped["scenario"],expected=expected,
                    original_menu=ref["menu"],original_proof=ref["proof"]))
    cases=[]
    for (act,tier),items in sorted(cohorts.items()):
        items.sort(key=lambda x:(len(x["source"]["deck"]),x["expected"]["short_verified"],x["menu"]["id"]))
        assert items
        chosen=items if len(items)<=24 else [items[i*len(items)//24] for i in range(24)]
        # Confirm has 22 Act-II roots. Use an additional accepted condition on
        # two of them to attain the same battle count without claiming new ancestry.
        for j in range(24-len(chosen)):
            item=chosen[j]
            archive=read(open_pin(item["original_menu"]))
            c=next(x for x in archive["scenarios"] if x["scenario"]["tier"]==tier and x["scenario"]!=item["scenario"])
            chosen.append(item|dict(scenario=c["scenario"],expected=c["options"][item["option"]]))
        cases.extend(chosen)
    assert len(cases)==144
    import random
    random.Random(230024).shuffle(cases)
    for i,c in enumerate(cases):
        c["id"]=i
    return dict(cases=cases,binary=plan["binary"],proof=plan["proof"],policy=sha(POLICY),source=pin(manifest))

def native_telemetry():
    import pipeline
    scores={}
    selected=pipeline.selected

    def choose(values,ends):
        start=time.perf_counter_ns()
        result=selected(values,ends)
        scores["selection"]["ns"]+=time.perf_counter_ns()-start
        scores["selection"]["calls"]+=1
        return result

    scores["selection"]=Counter()
    pipeline.selected=choose
    for name,lane in LAB.lanes.items():
        stage=scores[name]=Counter()
        sc=lane.sc
        forward, values=sc.model.forward, sc.values
        clock=[0,0]

        def measured_forward(*args,forward=forward,clock=clock,stage=stage):
            start=time.perf_counter_ns()
            stage["encode_and_pack_ns"]+=start-clock[0]
            y=forward(*args)
            clock[1]=time.perf_counter_ns()
            stage["forward_ns"]+=clock[1]-start
            stage["forward_calls"]+=1
            return y

        def measured_values(*args,values=values,clock=clock,stage=stage):
            clock[:]=time.perf_counter_ns(),0
            result=values(*args)
            stop=time.perf_counter_ns()
            stage["readout_ns"]+=stop-(clock[1] or clock[0])
            stage["score_calls"]+=1
            return result

        sc.model.forward=measured_forward
        sc.values=measured_values
    return scores

def setup(binary,proof,capture,meters,cache,actor,sync=None,telemetry=False):
    global LAB,SAMPLES,TRAFFIC,EVENT,OFFERS,SYNC,PROFILE
    SYNC=sync
    scratch=output()/"tmp"/str(os.getpid())
    scratch.mkdir()
    if actor:
        os.environ["THROUGHPUT_ACTOR_FILE"]=str(output()/f"actor-{os.getpid()}.jsonl")
    if telemetry:
        os.environ["FAST1_VERIFY_LOGITS"]="1"
    LAB=Standard(scratch,open_pin(binary),open_pin(proof))
    Finalize(None,LAB.close,exitpriority=100)
    LAB.check.meters=meters
    LAB.check.cache=cache
    check=LAB.check.check
    def checked(jobs):
        before=len(LAB.check.receipts)
        start=time.perf_counter_ns()
        result=check(jobs)
        if jobs:
            elapsed=time.perf_counter_ns()-start
            contents={k:(LAB.check.work/k).stat().st_size for k in ("jobs.json","episodes.json")}
            dat=dict(io_request_bytes=contents["jobs.json"],io_result_bytes=contents["episodes.json"],
                     roundtrip_ns=elapsed)
            if len(LAB.check.receipts)>before:
                LAB.check.receipts[-1].update(dat)
            else:
                LAB.check.receipts.append(dat)
        return result
    LAB.check.check=checked
    SAMPLES=[] if capture else None
    TRAFFIC=[] if capture else None
    EVENT=None
    OFFERS=None
    PROFILE=native_telemetry() if telemetry else None
    if capture:
        original_run=LAB.lab.run
        def wrapped_run(job,score,outer,clock,**kw):
            def invoke(message,fn,is_score):
                global EVENT,OFFERS
                if "first_offer" in message:
                    OFFERS=message["first_offer"]["step"]
                event=None
                if is_score or "first_quotes" in message:
                    is_b="chance_root" in message
                    root=message.get("chance_root")
                    step=root["entry_step"]+len(root["tape"]) if is_b else OFFERS if not is_score else None
                    kind="B" if is_b else "menu" if is_score else "C"
                    event=dict(kind=kind,step=step,start_ns=time.perf_counter_ns(),
                               capture=(kind,step) in FOCUS if FOCUS is not None else len(SAMPLES)<26,
                               calls=[],shapes=[])
                    EVENT=event
                try:
                    result=fn(message)
                    if event is not None:
                        event.update(answer=result[0] if is_score else result,
                                     stop_ns=time.perf_counter_ns())
                        TRAFFIC.append(event)
                    return result
                finally:
                    EVENT=None
            return original_run(job,lambda m:invoke(m,score,True),lambda m:invoke(m,outer,False),clock,**kw)
        LAB.lab.run=wrapped_run
        for name,lane in LAB.lanes.items():
            frozen=lane.sc.model.forward
            def record(table,indices,groups,name=name,frozen=frozen):
                start=time.perf_counter_ns()
                y=frozen(table,indices,groups)
                end=time.perf_counter_ns()
                EVENT["shapes"].append((name,list(table.shape),list(indices.shape),end-start,start))
                if EVENT["capture"]:
                    t,i=compact(table,indices)
                    SAMPLES.append((name,t,i,groups,y.numpy().copy(),end-start))
                return y
            lane.sc.model.forward=record
            scorer=lane.score
            def score(query,scorer=scorer):
                count=len(SAMPLES)
                ans,values=scorer(query)
                index=None
                if len(SAMPLES)>count:
                    assert len(SAMPLES)==count+1
                    ends=[q["end"] for q in query["c_menu"]]
                    SAMPLES[-1]+= ([(q["hp"],q.get("terminal",False)) for q in ends],ans,values)
                    index=count
                if EVENT["capture"]:
                    EVENT["calls"].append(index)
                return ans,values
            lane.score=score

def collect(c):
    global FOCUS
    FOCUS=c.get("focus")
    start=time.perf_counter()
    scenario=c["scenario"]
    query=dict(act2_standard=c["act"]==2,prefix=c["menu"]["tape"]+[c["option"]],
               enc=scenario["encounter"],hp=scenario["mode"],key=scenario["key"],rep22_progress=True)
    if PROFILE is not None:
        for stage in PROFILE.values():
            stage.clear()
    world,data=LAB.collect_battle(c["menu"]["seed"],query,ARM)
    native=time.perf_counter()-start
    if PROFILE is not None:
        data["throughput_native"]=dict(actor=read(LAB.lab.work/"actor-checks.json"),
                                board=read(LAB.lab.work/"compact-checks.json"),
                                python={k:dict(v) for k,v in PROFILE.items()})
    return query,world,data,native

def prove_in_one_request(seed,query,world,data):
    from live_runtime import proof_job
    base=p.full(seed,task="C",open=True,outer_query=query)
    short=[]
    for group in (data["b_receipts"],data["c_receipts"]):
        for quote in group:
            job=dict(base,outer_battle_prefix=world["tape"][:quote["step"]])
            short.extend(proof_job({"job":job},row) for row in quote["samples"])
    short=[job for job in short if job is not None]
    check=LAB.check.check
    response=None

    def replay(jobs):
        nonlocal response
        if response is None:
            assert len(jobs)==1 and jobs[0]==dict(base,paired_audit=world["tape"])
            main,*response=check(jobs+short)
            return [main]
        assert jobs==short and len(response)==len(short)
        return response

    LAB.check.check=replay
    try:
        return LAB.prove_battle(seed,query,ARM,world,data)
    finally:
        LAB.check.check=check

def prove(rep,c,item):
    query,world,data,native=item
    LAB.check.receipts.clear()
    start_proof=time.perf_counter()
    seed=c["menu"]["seed"]
    if c.get("bundle"):
        proof=prove_in_one_request(seed,query,world,data)
    else:
        proof=LAB.prove_battle(seed,query,ARM,world,data)
    proven=time.perf_counter()-start_proof
    assert proof["verified"] and not proof["invalid"]
    rank_native.equal(c["source"],proof["entry"]["source"],rank_native.INVENTORY)
    expected=c["expected"]
    assert (proof["status"],int(proof["hp"] if proof["win"] else 0),len(proof["actions"]),proof["short_verified"])==(
           expected["terminal"],expected["Y"],expected["actions"],expected["short_verified"]),c["id"]
    from act2_play import without_times
    core={k:proof[k] for k in ("actions","queries","conditional_B","conditional_C","fight","after","actual_proof")}
    digest=hashlib.sha256(p.orjson.dumps(without_times(core),option=p.orjson.OPT_SORT_KEYS)).hexdigest()
    data_bytes={}
    short=[]
    def quote_payload(quote):
        unproved=[]
        for sample in quote["samples"]:
            if "proof" in sample or "verified" in sample:
                short.append({k:sample[k] for k in ("proof","verified","key") if k in sample})
            unproved.append({k:v for k,v in sample.items() if k not in ("proof","verified")})
        return quote|{"samples":unproved}
    groups=dict(labels=expected,public=[proof["entry"],proof["after"],proof["fight"]["cs"]],
                keys=[query,c["scenario"]],actions=[proof["actions"],proof["fight"]["actions"]],
                search=[proof["queries"],*[quote_payload(r) for kind in ("B","C")
                               for r in proof[f"conditional_{kind}"]]],
                independent=[proof["actual_proof"],short],receipt=[LAB.check.receipts,digest])
    for key,obj in groups.items():
        raw=p.orjson.dumps(obj)
        t=time.perf_counter_ns()
        packed=gzip.compress(raw,compresslevel=1)
        data_bytes[key]=(len(raw),len(packed),time.perf_counter_ns()-t)
    receipts=list(LAB.check.receipts)
    path=output()/f"rep{rep}-{c['id']:03}.json.gz"
    write_start=time.perf_counter()
    rank_native.write_gzip(path,dict(proof=proof,meters=receipts))
    write=time.perf_counter()-write_start
    if SAMPLES is not None:
        import pickle
        quotes={k:{v["step"]:v for v in proof[f"conditional_{k}"]} for k in ("B","C")}
        for event in TRAFFIC:
            if event["capture"] and event["kind"] in quotes:
                event["receipt"]=quotes[event["kind"]][event["step"]]
        payload=pickle.dumps(dict(samples=SAMPLES,traffic=TRAFFIC,act=c["act"],tier=c["tier"]),protocol=5)
        assert len(payload)<6_000_000
        target=output()/f"input-{c['id']:03}.pkl"
        target.write_bytes(payload)
    return dict(rep=rep,id=c["id"],act=c["act"],tier=c["tier"],native_s=native,proof_s=proven,write_s=write,
                file=pin(path),bytes=data_bytes,digest=digest,short=proof["short_verified"],
                profile=world.get("profile1"),host=data.get("host"),searches=len(world["search_log"]),
                search_ns=sum(q["generation_ns"] for q in world["search_log"]),queries=data.get("queries"),
                b=len(proof["conditional_B"]),c=len(proof["conditional_C"]),meters=receipts,
                bundle=c.get("bundle",False),
                throughput_native=data.get("throughput_native"),
                native_stderr_bytes=(LAB.lab.work/"stderr").stat().st_size,
                proof_stderr_bytes=(LAB.check.work/"stderr").stat().st_size,
                wall=native+time.perf_counter()-start_proof)

def battle(task):
    rep,c=task
    if shutil.disk_usage(ROOT).free<150_000_000_000:
        return dict(rep=rep,id=c["id"],disk_stop=True)
    if SAMPLES is not None:
        SAMPLES.clear()
        TRAFFIC.clear()
    return prove(rep,c,collect(c))

def phased_work(task):
    rep,cases=task
    begin=time.perf_counter()
    collected=[]
    for c in cases:
        if shutil.disk_usage(ROOT).free<150_000_000_000:
            break
        collected.append((c,collect(c)))
    native_end=time.perf_counter()
    SYNC.wait(timeout=300)
    proof_start=time.perf_counter()
    rows=[prove(rep,c,result) for c,result in collected]
    return begin,native_end,proof_start,time.perf_counter(),rows

def focused(cases):
    import gzip
    ranked=defaultdict(list)
    for case in cases:
        path=ROOT/"prod6"/f"rep1-{case['id']:03}.json.gz"
        proof=p.orjson.loads(gzip.decompress(path.read_bytes()))["proof"]
        scores={r["step"]:r.get("scores") for r in proof["queries"]}
        for r in proof["conditional_B"]:
            if r["quote"] is not None:
                margin=scores[r["step"]][r["chosen"]]-r["quote"]
                ranked["B"].append((abs(margin-1),case["id"],r["step"],margin))
        for r in proof["conditional_C"]:
            q=r["estimates"]
            alternative=[v for k,v in q.items() if k!="F"]
            if "F" in q and alternative:
                margin=max(alternative)-q["F"]
                ranked["C"].append((abs(margin-1),case["id"],r["step"],margin))
    selected=defaultdict(list)
    picked={k:sorted(rows)[:12] for k,rows in ranked.items()}
    for k,rows in picked.items():
        for delta,i,step,margin in rows:
            selected[i].append((k,step))
    save(output()/"focus.json",dict(selected=picked,inspected={k:len(v) for k,v in ranked.items()},
                                   source=pin(ROOT/"prod6/result.json")))
    return [c|{"focus":selected[c["id"]]} for c in cases if c["id"] in selected]

def main():
    import sys
    if sys.argv[1]=="freeze":
        save(output()/"panel.json",panel())
        return
    file=ROOT/"panel/panel.json"
    plan=read(file)
    workers=int(sys.argv[1]); mode=sys.argv[2]; limit=int(sys.argv[3]); repeats=int(sys.argv[4])
    cases=plan["cases"][:limit]
    if mode=="actor":
        plan["binary"]=read(ROOT/"actor-wire/artifact.json")["binary"]
    if mode=="capture":
        cases=[c for a in (1,2) for t in ("N","E","Boss")
               for c in [c for c in cases if (c["act"],c["tier"])==(a,t)][:8]]
    if mode=="focus":
        cases=focused(cases)
    if mode in {"uncached","cache-check"}:
        cases=[next(c for c in cases if (c["act"],c["tier"])==(a,t)) for a in (1,2) for t in ("N","E","Boss")]
        cases+=plan["cases"][:12]
        cases=list({c["id"]:c for c in cases}.values())
    assert shutil.disk_usage(ROOT).free >=180_000_000_000 or len(cases)<=144
    from concurrent.futures import wait,FIRST_COMPLETED
    from guard import cpu as job_cpu
    wall=[]; results=[]
    from multiprocessing import get_context
    sync=get_context("spawn").Barrier(workers) if mode=="phased" else None
    with ProcessPoolExecutor(max_workers=workers,initializer=setup,
                             initargs=(plan["binary"],plan["proof"],mode in {"capture","focus"},
                                       mode!="plain",mode!="uncached",mode=="actor",sync,
                                       mode=="native-telemetry")) as pool:
        for rep in range(repeats):
            start=time.perf_counter()
            cpu0=job_cpu()
            if mode=="phased":
                parts=list(pool.map(phased_work,[(rep,cases[i::workers]) for i in range(workers)]))
                cases_done=[r for _,_,_,_,rows in parts for r in rows]
                results.extend(cases_done)
                wall.append(dict(seconds=time.perf_counter()-start,completed=len(cases_done),
                                 cpu_s=job_cpu()-cpu0,
                                 native_segment_s=max(p[1] for p in parts)-min(p[0] for p in parts),
                                 proof_write_segment_s=max(p[3] for p in parts)-min(p[2] for p in parts),
                                 startup_s=min(p[0] for p in parts)-start,
                                 native_barrier_s=max(p[1] for p in parts)-min(p[1] for p in parts)))
                continue
            tasks=iter(cases); active=set()
            stop=False
            def submit():
                if shutil.disk_usage(ROOT).free <150_000_000_000:
                    return
                item=next(tasks,None)
                if item is not None:
                    if mode=="proof-toggle":
                        item=item|{"bundle":rep in (1,2)}
                    active.add(pool.submit(battle,(rep,item)))
            for _ in range(workers):
                submit()
            count=0
            while active:
                done,active=wait(active,return_when=FIRST_COMPLETED)
                for future in done:
                    row=future.result()
                    if row.get("disk_stop"):
                        stop=True
                    else:
                        results.append(row)
                        count+=1
                        if count%24==0:
                            print(rep,count,time.perf_counter()-start,flush=True)
                    if not stop:
                        submit()
            wall.append(dict(seconds=time.perf_counter()-start,completed=count,cpu_s=job_cpu()-cpu0))
    save(output()/"result.json",dict(plan=pin(file),mode=mode,workers=workers,wall=wall,rows=results,
                                    benchmark_binary=plan["binary"],proof=plan["proof"]))

if __name__=="__main__":
    main()
