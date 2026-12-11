"""Trace the frozen collector's existing action classifier and rerun FULL."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import ExitStack
from datetime import datetime
from hashlib import sha256
import os
import shutil
import sys
from time import perf_counter, perf_counter_ns, thread_time_ns

import orjson

from plan_audit import ASSET, BASE, HERE, PREVIOUS, ROOT, check, execution, load, pin, save, sha

sys.path.insert(0,str(HERE.with_name("throughput-6")))
from tp6_config import FLOOR, POLICY, WARNING
from monitoring import SystemMonitor
import guard

DEADLINE = datetime.fromisoformat("2026-12-11T18:05:51+08:00")


def launch(name, limit, deadline):
    free = shutil.disk_usage(ASSET).free
    assert free >= FLOOR+3_000_000_000 and datetime.now(deadline.tzinfo) < deadline
    area = ROOT/name
    temp = area/"tmp"
    temp.mkdir(parents=True, exist_ok=False)
    base = load(PREVIOUS/"study.json")
    plan = load(PREVIOUS/"frozen-plan.json")
    assert plan["indexed"] and not plan["condition_reuse"] and sha(POLICY)==base["policy"]
    collector = check(plan["candidate"])
    proof = check(base["upstream"]["s"])
    projector = check(base["upstream"]["d"])
    cpp = check(load(collector)["binary"])
    check(load(projector)["binary"])
    roster = load(PREVIOUS/"encode-x/result.json")["panel"]
    check(roster)
    os.environ.update(THROUGHPUT_OUTPUT=str(area), FAST1_DEADLINE=deadline.isoformat(),
        TMP=str(temp), TEMP=str(temp), PYTHONDONTWRITEBYTECODE="1", TP2_MODE="EK",
        TP6_MODE="actor", TP6_SCORE_ROWS="indexed", TP6_TRACE="", TP6_SCORE_PROFILE="1",
        TP3_QUEUE="1", TP3_PROJECTOR=str(projector))
    guard.HERE, guard.OUT, guard.RAW = HERE, area, area
    monitor = SystemMonitor()
    try:
        save(area/"launch.json", dict(base=BASE, job=name, cases=limit, deadline=deadline.isoformat(), free=free,
             warning=free<WARNING, supervisor=guard.win.process_identity(os.getpid()), collector=pin(cpp),
             proof=pin(proof), projector=pin(projector), panel=roster, env=monitor.inventory(), start=monitor.sample()))
        guard.win.resources = lambda path, gpu=False: monitor.sample()
        return guard.supervise("trace_fixed",["--worker",name,"--limit",str(limit)])
    finally:
        monitor.close()


def observe(world, proof):
    events = world["chance_events"]
    details = world["rows"]
    tape = proof["fight"]["actions"]
    assert len(events)==len(details)==len(tape)>0
    observed = []
    for event, native, actual in zip(events,details,tape,strict=True):
        step, first_stop, binding = event
        assert step==actual[0] and native["native"]==actual[1] and binding["action"]==actual[2]
        board = native["board"]
        assert board and 0<=native["chosen"]<len(native["logits"])
        hand = Counter(c["kind"] for c in board["hand"])
        observed.append(dict(step=step, first_stop=first_stop, binding=binding, turn=board["round"],
            pending=board["choice"] is not None, energy=board["energy"], hp=board["hp"],
            duplicate_named_cards=any(count>1 for count in hand.values()),
            indexed_targets=[action for action in native["menu"] if action.startswith("PlayCard")],
            hand_facts=[[card["kind"],card["level"],card["cost"],card["base_cost"],card["enchantments"]]
                        for card in board["hand"]], exhausted=len(board["exhaust"])))
    counts = Counter()
    segments = []
    length = 0
    for index, action in enumerate(observed):
        after = observed[index+1] if index+1<len(observed) else None
        assert action["first_stop"] in ("deterministic","C","terminal","unknown_draw","mechanism_rng"), action
        counts[f"classifier/{action['first_stop']}"] += 1
        if not after:
            counts["battle_end"] += 1
        elif after["pending"] and not action["pending"]:
            counts["choice_opened"] += 1
        if after and after["turn"] != action["turn"]:
            counts["turn_transition"] += 1
        if action["first_stop"]=="deterministic":
            length += 1
        if (action["first_stop"]!="deterministic" or after is None or after["turn"]!=action["turn"]
                or after["pending"] and not action["pending"]):
            if length:
                segments.append(length)
            length = 0
    for query in proof["queries"]:
        selection = execution(query)
        if selection is None:
            continue
        begin = query["step"]
        actions = query["options"][selection[1]]["actions"]
        history = observed[begin:begin+len(actions)]
        assert [tape[x["step"]][1] for x in history]==actions
        for left,right in zip(history,history[1:]):
            assert left["first_stop"]=="deterministic" and left["turn"]==right["turn"], (begin,left,right)
            if not left["pending"] and right["pending"]:
                counts["selected_interior_choice_opening"] += 1
        counts[f"selected_final_classifier/{history[-1]['first_stop']}"] += 1
    return observed, dict(counts), segments


def run(name, limit):
    from bench import ARM, Standard, combined, query_for, without_times
    from client import Client
    from direct_pipe import DirectNative, DirectPool
    sys.path.insert(0,str(HERE.with_name("throughput-3")))
    from host_pipeline import HostStudy

    start = perf_counter()
    area = ROOT/name
    launch = load(area/"launch.json")
    refs = load(PREVIOUS/"study.json")["upstream"]
    historical = {row["id"]:row for row in load(PREVIOUS/"full-audit-output/encode-x.json.gz")["labels"]}
    cases = load(check(launch["panel"]))["cases"][:limit]
    assert len(cases)==limit
    totals = defaultdict(Counter)
    segment_lengths = defaultdict(Counter)
    references = []
    with ExitStack() as resources:
        pool = DirectPool(check(launch["collector"]),area/"tmp"/"native-pool",1,2,1)
        resources.callback(pool.close)
        scratch = area/"tmp"/"lane"
        scratch.mkdir()
        lab = Standard(scratch,check(load(check(refs["ek"]))["binary"]),check(refs["proof"]))
        resources.callback(lab.close)
        lab.lab.close()
        lab.lab = DirectNative(pool.specs()[0],blocking=True)
        native = lab.lab.run
        lab.lab.run = lambda job,*args,**kwargs: native(job|{"chance_events":True,"detail":True},*args,**kwargs)
        lab.check.close()
        client = lab.check = Client(check(launch["proof"]),"tp1-pipe")
        client.compact, client.window, client.profile = True,8,True
        host = HostStudy("D",lab)
        host.configure(client)
        ledger = resources.enter_context((area/"lane-00.jsonl").open("xb",buffering=0))
        publisher = host.publisher(ledger)
        resources.callback(publisher.close)
        for case in cases:
            assert shutil.disk_usage(ASSET).free >= FLOOR
            ident = case["id"]
            cpu = thread_time_ns()
            tick = perf_counter_ns()
            seed, query = case["menu"]["seed"],query_for(case)
            world, data = lab.collect_battle(seed,query,ARM)
            client.receipts.clear()
            proof = combined(lab,client,seed,query,world,data,Counter())
            verified = perf_counter_ns()
            digest = host.digest(case,proof)
            old = historical[ident]
            complete = sha256(orjson.dumps(without_times(proof),option=orjson.OPT_SORT_KEYS)).hexdigest()
            if digest!=old["digest"] or complete!=old["full_proof"]:
                save(area/f"first-difference-{ident:05}.json.gz", dict(case=case,old=old,digest=digest,proof=proof))
                raise AssertionError(f"fixed case {ident} changed with diagnostic enabled")
            assert 1+proof["short_verified"]==sum(r["host"]["jobs"] for r in client.receipts)
            observed, counts, segments = observe(world,proof)
            band = f'{case["act"]}/{case["tier"]}'
            totals[band].update(counts, battles=1, actual_actions=len(observed))
            segment_lengths[band].update(segments)
            raw = orjson.dumps(dict(proof=proof,digest=digest,meters=client.receipts,trace=observed,
                                    counts=counts,deterministic_segment_lengths=segments,reference=old["file"]))
            publisher.submit(dict(id=ident,act=case["act"],tier=case["tier"],digest=digest,full_proof=complete,
                  verified=verified,start=tick,stages={},host_cpu_cycles=[thread_time_ns()-cpu],
                  collector_cpu_ns=lab.lab.metrics["cpu_ns"],short=proof["short_verified"]),area/f"p00-{ident:05}.json.gz",raw)
            references.append(old["file"])
            if (ident+1)%24==0:
                publisher.drain()
                print("verified",publisher.stats["committed"],"/",limit,flush=True)
        publisher.close()
        assert len(references)==publisher.stats["committed"]==limit
    pool_receipt = load(area/"pool-control.json")
    assert pool_receipt["exit"]==0 and pool_receipt["summary"]["completed"]==limit
    save(area/"result.json",dict(cases=limit,wall_s=perf_counter()-start,trace_counts={k:dict(v) for k,v in totals.items()},
         segments={k:dict(v) for k,v in segment_lengths.items()}, historical=references, publisher=publisher.stats,
         ledger=pin(area/"lane-00.jsonl")))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("job")
    cli.add_argument("--limit",type=int,default=144)
    cli.add_argument("--deadline",type=datetime.fromisoformat,default=DEADLINE)
    cli.add_argument("--worker",action="store_true")
    args = cli.parse_args()
    assert args.job.isascii() and args.job.replace("-","").isalnum() and 1<=args.limit<=144
    if args.worker:
        run(args.job,args.limit)
    else:
        raise SystemExit(launch(args.job,args.limit,args.deadline))
