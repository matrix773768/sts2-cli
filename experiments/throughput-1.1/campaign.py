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

from stability_entry import POLICY, ROOT, TP0, TP1, disk_admits, open_pin, output, pin, read, save, sha
from bench import ARM, MODES, Standard, ancestry_groups, combined, groups, meters_of, p, publish, query_for, validated
from client import Client
from monitoring import affinity_mask, own_account, pin_lane, thread_accounts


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
    number, work, warm, refs, arms, baseline, core, probes_on, thread_probe, probe_interval, native_profile, host_mode = task
    assigned = pin_lane(core)
    home = output()/"tmp"/f"lane-{number:02}"
    home.mkdir()
    lab = Standard(home,open_pin(refs["binary"]),open_pin(refs["proof"]))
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
    try:
        def worker_masks():
            children=(lab.lab.proc,client.proc)
            result={"host":(os.getpid(),affinity_mask()),
                    **{role:(proc.pid,affinity_mask(proc._handle))
                       for role,proc in zip(("collector","verifier"),children,strict=True)}}
            assert all(mask==assigned for _,mask in result.values()), (assigned,result)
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
            seed,query = case["menu"]["seed"],query_for(case)
            start = clock()
            if host and host.profile:
                host.profile.begin()
            collector = lab.lab.proc
            proof_proc = client.proc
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
            digest = host.digest(case,proof) if host else validated(case,proof)
            if phase is not None and case["id"] in baseline and digest != baseline[case["id"]]:
                save(output()/f"first-difference-{phase}-{case['id']}.json.gz",
                     dict(historical=baseline[case["id"]],actual=digest,proof=proof))
                raise RuntimeError(f"frozen semantic mismatch case {case['id']}")
            if phase is None:
                return None
            before_serialize = clock()
            record=dict(proof=proof,meters=stamps,digest=digest)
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
            native = delta(own_account(lab.lab.proc._handle),native0)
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
                        **({"o96_profile":world["perf21_search"]} if native_profile else {}),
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
                final_masks=worker_masks()
                final_threads=thread_accounts(tree) if tree else {}
                thread_deltas={k:sorted((max(0,v-threads_before[k][t]) for t,v in after.items()
                                           if t in threads_before[k]),reverse=True) for k,after in final_threads.items() if k in threads_before}
                phases.append(dict(start=begin,end=finish,job_begin=cpu0,job_end=cpu_end,complete=count,
                                   verifier_memory=client.memory(),mask=assigned,affinity_start=initial_masks,
                                   affinity_end=final_masks,thread_deltas=thread_deltas,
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
        SYNC.abort()
        if client is not None:
            client.err.flush()
            save(output()/f"lane-{number:02}-failure.json",dict(
                verifier=(client.work/"stderr").read_text(errors="replace")[-12000:]))
        raise
    finally:
        if client is not None:
            client.close()
        if probe is not None:
            probe.close()
        lab.check=idle
        lab.close()


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("panel",choices=("fixed","inventory","extension","holdout"))
    cli.add_argument("--workers",type=int,default=6)
    cli.add_argument("--arms",default="ASSA")
    cli.add_argument("--arrangement",choices=("dynamic","cohort"),default="dynamic")
    cli.add_argument("--core",choices=("default","p","e"),default="default")
    cli.add_argument("--affinity-masks", nargs="+", type=lambda value:int(value,0))
    cli.add_argument("--limit",type=int)
    cli.add_argument("--menu-cap",type=int,help="Matched supplemental cap, balanced across Acts I and II")
    cli.add_argument("--menu-skip",type=int,default=0,help="Skip this many menus per Act before applying the cap")
    cli.add_argument("--baseline-ledgers",type=Path,help="Certified phase-zero evidence from the same production panel")
    cli.add_argument("--collector-artifact",type=Path,help="Use an isolated collector; leave independent proof unchanged")
    cli.add_argument("--native-profile",action="store_true")
    cli.add_argument("--host-mode",choices=("P","Q","B","C","D","E","F"))
    cli.add_argument("--probe",action="store_true")
    cli.add_argument("--probe-interval",type=int,default=180,help="Seconds between fixed native probe samples")
    cli.add_argument("--threads",action="store_true",help="Read matched owned-thread CPU endpoints")
    args=cli.parse_args()
    assert 1<=args.workers<=12 and args.arms and set(args.arms)<={"A","S"}
    assert args.probe_interval>=60
    assert args.menu_skip>=0 and (not args.menu_skip or args.menu_cap)
    assert args.core=="default" or args.workers==1
    assert not args.affinity_masks or (args.core=="default" and len(set(args.affinity_masks))==len(args.affinity_masks)==args.workers)
    begin=clock()
    fixed=TP0/"panel/panel.json"
    if args.panel in ("inventory","extension"):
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
    ref["candidate"]=read(TP1/"frozen-choice/selection.json")["verifier"]
    if "candidate" in plan:
        assert ref["candidate"]==plan["candidate"]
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
    tasks=[(i,allocation,warm[i],ref,args.arms,baseline,layout[i],args.probe,args.threads,args.probe_interval*10**9,args.native_profile,args.host_mode)
           for i,allocation in enumerate(allocations)]
    with ProcessPoolExecutor(max_workers=len(tasks),mp_context=ctx,initializer=initialize,
                             initargs=(ctx.Barrier(len(tasks)),ctx.Value("i",0) if dynamic else None)) as workers:
        results=list(workers.map(run_lane,tasks))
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
         completed=sum(x["completed"] for x in phases)))
    print([(a["mode"],a["completed"],round(a["wall_ns"]/1e9,3)) for a in phases],flush=True)


if __name__=="__main__":
    main()
