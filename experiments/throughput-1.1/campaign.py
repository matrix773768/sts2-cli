"""Compare frozen A/S entries without replacing collection, FULL verification or semantics."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
import gzip
import os
from pathlib import Path
import sys
from time import perf_counter_ns as clock, thread_time_ns
from traceback import format_exc

from stability_entry import POLICY, ROOT, TP0, TP1, disk_admits, open_pin, output, pin, read, save, sha
from bench import ARM, MODES, Standard, ancestry_groups, combined, groups, meters_of, p, publish, query_for, validated
from client import Client
from monitoring import affinity_mask, own_account, open_process, close as close_handle, pin_lane, thread_accounts


SYNC = None
CURSOR = None


def initialize(sync,cursor):
    global SYNC,CURSOR
    SYNC,CURSOR = sync,cursor


def take_cases(groups):
    if CURSOR is None:
        yield from groups
        return
    while disk_admits():
        with CURSOR.get_lock():
            index = CURSOR.value
            if index>=len(groups):
                return
            CURSOR.value += 1
        yield from groups[index]


def delta(after,before):
    return [a-b if a is not None and b is not None and a>=b else None for a,b in zip(after,before,strict=True)]


def run_lane(task):
    from guard import cpu as job_cpu
    number, work, warm, refs, arms, baseline, core, probes_on, thread_probe, probe_interval, native_profile, host_mode, pool_spec, score_spec, pool_p_mask, unified = task
    if unified:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"throughput-5"))
        from unified import run_lane as schedule
        return schedule(task,take_cases,SYNC,CURSOR)
    assigned = pin_lane(core)
    home = output()/"tmp"/f"lane-{number:02}"
    home.mkdir()
    lab = Standard(home,open_pin(refs["binary"]),open_pin(refs["proof"]))
    if pool_spec:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"throughput-4"))
        original_lab=lab.lab
        if pool_spec[0] in ("direct","direct-blocking"):
            from direct_pipe import DirectNative
            lab.lab=DirectNative(pool_spec[1],blocking=pool_spec[0]=="direct-blocking")
        else:
            from pool_bridge import PoolNative
            lab.lab=PoolNative(pool_spec[1])
        original_lab.close()
    scorer = None
    if score_spec:
        from score_bridge import attach
        scorer = attach(lab.lanes,score_spec)
    host = None
    if host_mode:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"throughput-3"))
        from host_pipeline import HostStudy
        host = HostStudy(host_mode,lab)
    if native_profile:
        native_run = lab.lab.run
        lab.lab.run = lambda job,*args,**kwargs: native_run(job | {"perf21_search":True},*args,**kwargs)
    idle = lab.check
    idle.close()
    probe = None
    client = None
    publisher = None
    lane_file = output()/f"lane-{number:02}.jsonl"
    phases = []
    shared_collector=None
    try:
        if pool_spec:
            shared_collector=open_process(0x1000,False,lab.lab.pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        def worker_masks():
            children={"verifier":client.proc}
            if not pool_spec:
                children["collector"]=lab.lab.proc
            result={"host":(os.getpid(),affinity_mask()),
                    **{role:(proc.pid,affinity_mask(proc._handle)) for role,proc in children.items()}}
            if pool_spec:
                result["collector"]=(lab.lab.pid,lab.lab.mask)
            assert all(mask==(pool_p_mask if name=="collector" and pool_p_mask else assigned)
                       for name,(_,mask) in result.items()), (assigned,result)
            return result

        if probes_on and number==0:
            from probes import Probe
            probe_home = output()/"tmp"/"probes"
            probe_home.mkdir()
            probe = Probe(probe_home,assigned)

        def execute(case,mode,phase):
            _,bundle,compact,window,profile = MODES[mode]
            client.compact,client.window,client.profile = compact,window if phase is not None else 0,profile
            client.receipts.clear()
            seed=case["menu"]["seed"]
            query=case["study_query"] if "study_query" in case else query_for(case)
            start = clock()
            if host and host.profile:
                host.profile.begin()
            collector = lab.lab.proc
            proof_proc = client.proc
            if scorer:
                scorer.reset()
            native0 = own_account(collector._handle) if collector else (0,0)
            independent0 = own_account(proof_proc._handle) if proof_proc else (0,0)
            python0 = own_account()
            thread0 = thread_time_ns() if publisher else None
            world,data = lab.collect_battle(seed,query,ARM)
            collected = clock()
            if bundle:
                if host:
                    proof = host.do("proof_assembly_checks_other",combined,lab,client,seed,query,world,data,Counter())
                else:
                    proof = combined(lab,client,seed,query,world,data,Counter())
            else:
                proof = lab.prove_battle(seed,query,ARM,world,data)
            verified = clock()
            stamps = list(client.receipts)
            assert 1+proof["short_verified"]==sum(r["host"]["jobs"] for r in stamps)
            if refs.get("search_study"):
                from bench import digest as verified_digest, rank_native
                assert proof["verified"] is True and not proof["invalid"]
                keys=tuple(case["source"]) if query.get("tp8_natural") else rank_native.INVENTORY
                rank_native.equal(case["source"],proof["entry"]["source"],keys)
                digest = verified_digest(proof)
            else:
                digest = host.digest(case,proof) if host else validated(case,proof)
            if phase is not None and case["id"] in baseline and digest != baseline[case["id"]]:
                save(output()/f"first-difference-{phase}-{case['id']}.json.gz",
                     dict(historical=baseline[case["id"]],actual=digest,proof=proof))
                raise RuntimeError(f"frozen semantic mismatch case {case['id']}")
            if phase is None:
                return None
            before_serialize = clock()
            record=dict(proof=proof,meters=stamps,digest=digest)
            if "tp71_root_trace" in world:
                record["search_observation"] = world["tp71_root_trace"]
            if "tp8_offers" in world:
                record["search_offers"] = world["tp8_offers"]
                record["battle_observation"] = {k:world.get(k) for k in ("turns","profile1")}
                record["battle_observation"]["host_quotes"] = {k:v for k,v in data["host"].items()
                    if k.startswith(("B_quotes_","C_quotes_","c_host_"))}
            raw = host.do("evidence_serialize",p.orjson.dumps,record) if host else p.orjson.dumps(record)
            serialized = clock()
            body = (host.do("evidence_compress",gzip.compress,raw,compresslevel=1,mtime=0)
                    if host and not publisher else None if publisher else gzip.compress(raw,compresslevel=1,mtime=0))
            compressed = clock()
            path=output()/f"p{phase:02}-{case['id']:05}.json.gz"
            if not publisher:
                file,new = host.publish(path,body,digest) if host else publish(path,body,digest)
                assert new
            end = clock()
            native = [lab.lab.metrics["cpu_ns"],None] if pool_spec else delta(own_account(lab.lab.proc._handle),native0)
            independent = delta(own_account(client.proc._handle),independent0)
            python = [thread_time_ns()-thread0,None] if publisher else delta(own_account(),python0)
            stages = dict(native=collected-start,proof=verified-collected,digest=before_serialize-verified,
                          serialize=serialized-before_serialize,compress=compressed-serialized,publish=end-compressed)
            return dict(id=case["id"],mode=mode,phase=phase,act=case["act"],tier=case["tier"],start=start,
                        collected=collected,verified=verified,end=end,digest=digest,short=proof["short_verified"],
                        stages=stages,collector_cpu_cycles=native,verifier_cpu_cycles=independent,
                        host_cpu_cycles=python, o96_ns=sum(q["generation_ns"] for q in world["search_log"]),
                        o96_roots=len(world["search_log"]),
                        **({"host_profile":host.snapshot(raw,body,stamps,data["host"])} if host and host.profile else {}),
                        **({"pool":dict(lab.lab.metrics,host={k:data["host"].get(k,0) for k in ("request_bytes","reply_bytes","episode_bytes")})} if pool_spec else {}),
                        **({"shared_score":dict(scorer.metrics)} if scorer else {}),
                        **({"o96_profile":world["perf21_search"],"score_profile":data["host"]["C_score"]} if native_profile else {}),
                        source_steps=sum(m.get("native",{}).get("source_prefix_steps",0) for m in stamps),
                        ancestor_hits=sum(m.get("native",{}).get("ancestor_hits",0) for m in stamps),
                        **({"_pending":(path,raw)} if publisher else {"file":file}))

        with lane_file.open("xb",buffering=0) as ledger, ExitStack() as phase_cleanup:
            for phase,mode in enumerate(arms):
                transport=MODES[mode][0]
                client=Client(open_pin(refs["proof"] if mode=="A" else refs["candidate"]),transport)
                if host:
                    host.configure(client)
                lab.check=client
                if disk_admits():
                    execute(warm,mode,None)
                    initial_masks=worker_masks()
                    if probe and phase==0:
                        probe.sample("before",phase)
                else:
                    raise RuntimeError("storage guard refused warm-up")
                SYNC.wait(timeout=240)
                if CURSOR is not None:
                    if number==0:
                        CURSOR.value=0
                    SYNC.wait(timeout=240)
                if thread_probe and lab.lab.proc is not None and client.proc is not None:
                    tree={os.getpid():"host",lab.lab.proc.pid:"collector",client.proc.pid:"verifier"}
                    threads_before=thread_accounts(tree)
                else:
                    tree={}
                    threads_before={}
                begin=clock()
                cpu0=job_cpu()
                collector_begin=own_account(shared_collector) if shared_collector else None
                next_probe=begin+probe_interval
                count=0
                publisher=host.publisher(ledger) if host else None
                publication_profile=Counter() if host and host.profile else None
                if publisher:
                    phase_cleanup.callback(publisher.close)
                for case in take_cases(work):
                    if not disk_admits():
                        break
                    if probe and clock()>=next_probe:
                        probe.sample("during",phase)
                        next_probe=clock()+probe_interval
                    row=execute(case,mode,phase)
                    if publisher:
                        path,raw=row.pop("_pending")
                        publisher.submit(row,path,raw)
                    elif publication_profile is None:
                        ledger.write(p.orjson.dumps(row)+b"\n")
                    else:
                        cpu,wall=thread_time_ns(),clock()
                        receipt=p.orjson.dumps(row)+b"\n"
                        serialized_cpu,serialized_wall=thread_time_ns(),clock()
                        ledger.write(receipt)
                        publication_profile.update(serialize_cpu_ns=serialized_cpu-cpu,serialize_wall_ns=serialized_wall-wall,
                            append_cpu_ns=thread_time_ns()-serialized_cpu,append_wall_ns=clock()-serialized_wall,bytes=len(receipt))
                    count+=1
                    if count%80==0:
                        published=publisher.stats["committed"] if publisher else count
                        print(f"lane={number} phase={phase} mode={mode} FULL={published}",flush=True)
                if publisher:
                    publisher.close()
                    assert publisher.stats["committed"]==count
                finish=clock()
                cpu_end=job_cpu()
                collector_end=own_account(shared_collector) if shared_collector else None
                final_masks=worker_masks()
                final_threads=thread_accounts(tree) if tree else {}
                thread_deltas={k:sorted((max(0,v-threads_before[k][t]) for t,v in after.items()
                                           if t in threads_before[k]),reverse=True) for k,after in final_threads.items() if k in threads_before}
                phases.append(dict(start=begin,end=finish,job_begin=cpu0,job_end=cpu_end,complete=count,
                                   verifier_memory=client.memory(),mask=assigned,affinity_start=initial_masks,
                                   affinity_end=final_masks,thread_deltas=thread_deltas,
                                   **({"collector_begin":collector_begin,"collector_end":collector_end} if shared_collector else {}),
                                   **({"publication_profile":dict(publication_profile)} if publication_profile is not None else {}),
                                   **({"publisher":publisher.stats} if publisher else {})))
                publisher=None
                print(f"lane={number} phase={phase} mode={mode} completed={count}",flush=True)
                SYNC.wait(timeout=240)
                if probe and phase==len(arms)-1 and disk_admits():
                    probe.sample("after",phase)
                client.close()
                client=None
        return phases
    except BaseException:
        if client is not None:
            client.err.flush()
            save(output()/f"lane-{number:02}-failure.json",dict(
                verifier=(client.work/"stderr").read_text(errors="replace")[-12000:], error=format_exc(),
                case=case.get("id") if "case" in locals() else None))
        SYNC.abort()
        raise
    finally:
        if shared_collector:
            close_handle(shared_collector)
        if client is not None:
            client.close()
        if probe is not None:
            probe.close()
        if scorer:
            scorer.close()
        lab.check=idle
        lab.close()


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("panel",choices=("fixed","inventory","extension","holdout","study"))
    cli.add_argument("--workers",type=int,default=6)
    cli.add_argument("--arms",default="ASSA")
    cli.add_argument("--arrangement",choices=("dynamic","cohort"),default="dynamic")
    cli.add_argument("--core",choices=("default","p","e"),default="default")
    cli.add_argument("--affinity-masks", nargs="+", type=lambda value:int(value,0))
    cli.add_argument("--limit",type=int)
    cli.add_argument("--menu-cap",type=int,help="Matched supplemental cap, balanced across Acts I and II")
    cli.add_argument("--menu-skip",type=int,default=0,help="Skip this many menus per Act before applying the cap")
    cli.add_argument("--baseline-ledgers",type=Path,help="Certified phase-zero evidence from the same production panel")
    cli.add_argument("--study-panel",type=Path,help="Frozen experimental roster for intentionally different strategies")
    cli.add_argument("--study-proof-artifact",type=Path)
    cli.add_argument("--collector-artifact",type=Path,help="Use an isolated collector; leave independent proof unchanged")
    cli.add_argument("--native-profile",action="store_true")
    cli.add_argument("--host-mode",choices=("P","Q","B","C","D","E","F"))
    cli.add_argument("--pool-artifact",type=Path)
    cli.add_argument("--pool-mode",choices=("pool","shared","compact"))
    cli.add_argument("--pool-executors",type=int,default=8)
    cli.add_argument("--pool-slots",type=int,default=16)
    cli.add_argument("--pool-direct",action="store_true")
    cli.add_argument("--pool-blocking-reader",action="store_true")
    cli.add_argument("--pool-native-p",action="store_true")
    cli.add_argument("--unified",type=int)
    cli.add_argument("--unified-trace",action="store_true")
    cli.add_argument("--probe",action="store_true")
    cli.add_argument("--probe-interval",type=int,default=180,help="Seconds between fixed native probe samples")
    cli.add_argument("--threads",action="store_true",help="Read matched owned-thread CPU endpoints")
    args=cli.parse_args()
    assert 1<=args.workers<=12 and args.arms and set(args.arms)<={"A","S"}
    assert args.probe_interval>=60
    assert args.menu_skip>=0 and (not args.menu_skip or args.menu_cap)
    assert args.core=="default" or args.workers==1
    assert not args.affinity_masks or (args.core=="default" and len(set(args.affinity_masks))==len(args.affinity_masks)==args.workers)
    assert bool(args.pool_mode)==bool(args.pool_artifact)
    assert not args.pool_direct or args.pool_mode
    assert not args.pool_blocking_reader or args.pool_direct
    assert not args.pool_native_p or args.pool_mode
    assert not args.unified_trace or args.unified
    assert not args.unified or (args.pool_mode=="pool" and args.pool_direct and args.pool_blocking_reader
        and args.arrangement=="dynamic" and args.arms=="S" and args.workers<=args.unified==args.pool_slots)
    assert not args.pool_mode or (args.core=="default" and not args.affinity_masks and args.host_mode=="D" and args.pool_slots>=args.workers)
    assert bool(args.study_panel)==(args.panel=="study")
    assert not args.study_proof_artifact or args.panel=="study"
    if args.panel=="study":
        assert args.study_panel and args.arms=="S" and args.arrangement=="dynamic" and not args.baseline_ledgers
    begin=clock()
    fixed=TP0/"panel/panel.json"
    if args.panel=="study":
        path=args.study_panel
        plan=read(path)
        cases=plan["cases"]
        if args.limit:
            cases=cases[:args.limit]
        assert cases and len({case["id"] for case in cases})==len(cases)
        cohorts=ancestry_groups(cases)
        baseline={}
    elif args.panel in ("inventory","extension"):
        path=ROOT/("freeze-v2" if args.panel=="inventory" else "freeze-extension")/"panel.json.gz"
        plan=read(path)
        menus=plan["menus"]
        if args.menu_cap:
            assert args.menu_cap%2==0 and 2<=args.menu_cap<=len(menus)
            selected = slice(args.menu_skip, args.menu_skip+args.menu_cap//2)
            menus=[m for act in (1,2) for m in [x for x in menus if x["group"][0]["act"]==act][selected]]
            assert len(menus)==args.menu_cap
        cohorts=[m["group"] for m in menus]
        cases=[c for group in cohorts for c in group]
        assert args.arrangement=="dynamic" and args.limit is None
        baseline={}
        if args.baseline_ledgers:
            historic=read(args.baseline_ledgers/"result.json")
            assert historic["panel"]==pin(path)
            selected={case["id"] for case in cases}
            for file in sorted(args.baseline_ledgers.glob("lane-*.jsonl")):
                with file.open("rb") as ledger:
                    for line in ledger:
                        row=p.orjson.loads(line)
                        if row["phase"]==0 and row["id"] in selected:
                            assert row["id"] not in baseline
                            baseline[row["id"]]=row["digest"]
            assert baseline.keys()==selected
    else:
        assert not args.menu_cap and not args.baseline_ledgers
        path=fixed if args.panel=="fixed" else TP1/"holdout-panel/panel.json"
        plan=read(path)
        cases=plan["cases"]
        if args.limit:
            assert args.limit%6==0
            cases=[c for a in (1,2) for t in ("N","E","Boss")
                   for c in [row for row in cases if (row["act"],row["tier"])==(a,t)][:args.limit//6]]
        cohorts=ancestry_groups(cases)
        if args.panel=="fixed":
            baseline=meters_of(read(TP0/"prod6b/result.json"))
        else:
            historical=read(TP1/"holdout-run/result.json")
            assert historical["panel"]==pin(path)
            old=defaultdict(set)
            for row in historical["rows"]:
                old[row["id"]].add(row["digest"])
            assert all(len(values)==1 for values in old.values())
            baseline={case: next(iter(values)) for case,values in old.items()}
        assert {case["id"] for case in cases}<=baseline.keys()
    assert plan["policy"]==sha(POLICY)
    ref={k:plan[k] for k in ("binary","proof")}
    if args.panel=="study":
        ref["search_study"]=True
    ref["candidate"]=read(TP1/"frozen-choice/selection.json")["verifier"]
    if "candidate" in plan:
        assert ref["candidate"]==plan["candidate"]
    if args.study_proof_artifact:
        ref["candidate"]=read(args.study_proof_artifact)["binary"]
    if args.collector_artifact:
        ref["binary"]=read(args.collector_artifact)["binary"]
    dynamic=args.arrangement=="dynamic"
    if dynamic:
        # Fixed same ordering for A/S, heavier cohorts first using public features only.
        cohorts.sort(key=lambda g:sum(len(x["source"]["deck"])+12*(x["tier"]=="N") for x in g),reverse=True)
        allocations=[cohorts]*args.workers
    else:
        allocations=groups(cases,args.workers,"cohort")
    warm=read(fixed)["cases"][:args.workers]
    from multiprocessing import get_context
    ctx=get_context("spawn")
    layout=args.affinity_masks or [args.core]*args.workers
    pool_specs=score_specs=[None]*args.workers
    pool_meta=None
    pool_p_mask=None
    with ExitStack() as services:
        if args.pool_mode:
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"throughput-4"))
            if args.pool_direct:
                from direct_pipe import DirectPool as Broker
            else:
                from pool_bridge import Broker
            pool_meta=read(args.pool_artifact)["binary"]
            broker=Broker(open_pin(pool_meta),output()/"tmp"/"native-pool",args.pool_executors,args.pool_slots,args.workers,
                          migrate=os.getenv("TP4_FORCE_MIGRATION")=="1",shadow=os.getenv("TP4_ACTOR_SHADOW")=="1")
            services.callback(broker.close)
            if args.pool_native_p:
                from pool_bridge import bind_performance
                native=broker.proc if args.pool_direct else broker.engine.proc
                pool_p_mask=bind_performance(native)
                if args.pool_direct:
                    broker.mask=pool_p_mask
            transport="direct-blocking" if args.pool_blocking_reader else "direct" if args.pool_direct else "broker"
            pool_specs=[(transport,spec) for spec in broker.specs()]
            if args.pool_mode in ("shared","compact"):
                from score_bridge import ScoreService
                score_service=ScoreService(args.workers,args.pool_mode)
                services.callback(score_service.close)
                score_specs=score_service.specs()
        per_host,extra=divmod(args.unified or 0,args.workers)
        tasks=[(i,allocation,warm[i],ref,args.arms,baseline,layout[i],args.probe,args.threads,args.probe_interval*10**9,
                args.native_profile,args.host_mode,pool_specs[i],score_specs[i],pool_p_mask,
                (per_host+int(i<extra),args.unified_trace) if args.unified else None)
               for i,allocation in enumerate(allocations)]
        with ProcessPoolExecutor(max_workers=len(tasks),mp_context=ctx,initializer=initialize,
                                 initargs=(ctx.Barrier(len(tasks)),ctx.Value("i",0) if dynamic else None)) as workers:
            results=list(workers.map(run_lane,tasks))
    if pool_meta:
        receipt=read(output()/"pool-control.json")
        assert receipt["exit"]==0 and not receipt["error"] and not receipt["broker_errors"] and not receipt["active_handlers"],receipt
        assert receipt["summary"]["completed"]==sum(row["complete"] for lanes in results for row in lanes)+args.workers*len(args.arms),receipt
    by_phase=defaultdict(dict)
    errors=[]
    for log in sorted(output().glob("lane-*.jsonl")):
        with log.open("rb") as stream:
            for line in stream:
                row=p.orjson.loads(line)
                seen=by_phase[row["phase"]]
                assert row["id"] not in seen
                seen[row["id"]]=(row["digest"],row["file"])
    phases=[]
    for i,mode in enumerate(args.arms):
        lanes=[r[i] for r in results]
        start,end=min(r["start"] for r in lanes),max(r["end"] for r in lanes)
        completed=len(by_phase[i])
        assert completed==sum(x["complete"] for x in lanes)
        for idx,(value,ref_file) in by_phase[i].items():
            first=by_phase[0].get(idx)
            if first and first[0]!=value:
                errors.append(dict(case=idx,phase=i,reference=first,alternate=(value,ref_file)))
        phases.append(dict(mode=mode,start=start,end=end,completed=completed,wall_ns=end-start,
                           cpu_s=max(r["job_end"] for r in lanes)-min(r["job_begin"] for r in lanes),
                           tail_ns=end-min(r["end"] for r in lanes),lanes=lanes))
    if errors:
        save(output()/"first-differences.json",errors)
        raise RuntimeError("A/S semantic differences; no equivalent performance result")
    save(output()/"result.json",dict(panel=pin(path),workers=args.workers,configuration=ref,core=args.core,
         expected=len(cases),phases=phases,wall_ns=clock()-begin,arrangement=args.arrangement,
         completed=sum(x["completed"] for x in phases),**({"pool_binary":pool_meta,"pool_mode":args.pool_mode,
                    "transport":transport,"native_p_mask":pool_p_mask} if pool_meta else {}),
         **({"unified_slots":args.unified} if args.unified else {})))
    print([(a["mode"],a["completed"],round(a["wall_ns"]/1e9,3)) for a in phases],flush=True)


if __name__=="__main__":
    main()
