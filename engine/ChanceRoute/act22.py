"""Freeze and execute matched, rotated first-act batches with separate proofs."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
from itertools import permutations
from multiprocessing.util import Finalize
from time import perf_counter, time
import traceback

from paths22 import CHANCE21, DOMAINS, RAW_ROUTE, ROUTE, ROUTES, cutoff, isolation, open_pin, pin, read, save, sha
from act21 import collect_summary
from chance_analyze import clustered
from chance_design import rank
from chance_runtime import Proof
from guard import cpu
from live_runtime import proof_job
from metrics21 import mean
from native21 import ACT_TERMINAL, make_root
from native22 import RouteSession, digest, fight_job, p

WORKER = None
WAVE = 144
CHUNK = 12
ORDERS = tuple(permutations(ROUTES))


def initialize(warm, cached_proof=False, profile_host=False):
    global WORKER
    WORKER = RouteSession(cached_proof=cached_proof, host_profile=profile_host)
    Finalize(None, WORKER.close, exitpriority=25)
    if warm:
        for name in ROUTES:
            _, row = WORKER.world(DOMAINS["engineering"][0], name, deferred=True)
            assert row["status"] in ACT_TERMINAL and not row["invalid"]


def parity(a, b):
    """Compare physical route, admitted policy and every retained cached quote."""
    x, y = a["world"], b["world"]
    assert all(x[k] == y[k] for k in ("tape", "hash", "settled", "status", "unsupported"))
    def quotes(r):
        return [([q[k] for k in ("step", "entry", "actor", "quote", "applied", "chosen", "path", "board")],
                 [{k: v for k, v in s.items() if k != "native_profile"} for s in q["samples"]])
                for q in r["b_receipts"]]
    old, new = quotes(a), quotes(b)
    for i, (x, y) in enumerate(zip(old, new, strict=True)):
        assert x == y, (i, x[0], y[0], [sorted(set(u)^set(v)) for u, v in zip(x[1], y[1], strict=True)])


def pilot_case(seed):
    states = {}
    for arm in ROUTES:
        w, r = WORKER.world(seed, arm, trace=True)
        assert r["verified"] and not r["invalid"] and w["status"] in ACT_TERMINAL, (arm, r.get("failure"))
        assert all(q["room"] in ("Elite", "Boss") for q in r["b_receipts"]) if arm == "B2" else True
        assert arm == "B2-NBC" or not r["c_receipts"]
        states[arm] = r
    reference = RouteSession(revision="1")
    try:
        # Here the original Python driver is invoked on the archival R1 collector.
        from native21 import Session
        old_world, old = Session.run(reference, p.full(seed, infer=True, extended=True), "B2", trace=True)
        Session.verify_world(reference, old_world, p.full(seed, infer=True, extended=True), old)
        assert old["verified"], old.get("failure")
        parity(old, states["B2"])
    finally:
        reference.close()
    path = RAW_ROUTE / "engineering" / f"{seed}.json.gz"
    save(path, dict(seed=seed, paired_with_frozen_B2=True, old=old, arms=states))
    return dict(seed=seed, file=pin(path), b=sum(r["b_label_verified"] for r in states.values()),
                c=states["B2-NBC"]["c_label_verified"], changes=states["B2-NBC"]["c_overrides"])


def pilot(lanes):
    first, size = DOMAINS["engineering"]
    start = perf_counter()
    with ProcessPoolExecutor(lanes, initializer=initialize, initargs=(False,)) as pool:
        rows = list(pool.map(pilot_case, range(first, first + size)))
    assert sum(r["changes"] for r in rows) and sum(r["c"] for r in rows)
    save(ROUTE / "engineering.json", dict(passed=True, attempts=len(rows) * len(ROUTES),
         archival_B2_parity=len(rows), rows=rows, wall_s=perf_counter() - start))
    print("engineering passed", len(rows), "paired worlds", flush=True)


def play(item):
    phase, wave, arm, seeds = item
    path = RAW_ROUTE / phase / "play" / f"{wave:03d}" / arm / f"{seeds[0]}.json.gz"
    if path.exists():
        return pin(path)
    rows = []
    for seed in seeds:
        try:
            world, data = WORKER.world(seed, arm, deferred=True)
            assert not data["invalid"]
            world["search_log"] = [q for q in world["search_log"] if "chance_override" in q]
            keep = ("world", "status", "hash", "cards", "settled", "tape", "picks", "unsupported", "search_log", "all_card_picks")
            rows.append(dict(seed=seed, result=data, world={k: world[k] for k in keep}))
        except Exception:
            rows.append(dict(seed=seed, result=dict(arm=arm, status="EngineeringFailure", verified=False,
                                                   failure=traceback.format_exc())))
            WORKER.reset()
    save(path, dict(phase=phase, wave=wave, arm=arm, seeds=seeds, rows=rows))
    return pin(path)


def outside(world, seed):
    tape = world["tape"]
    job = p.full(seed, infer=True, extended=True, record=True, open=True, search=False, force=tape, max_steps=len(tape))
    # Force the complete already-verified actual tape. No search or policy feedback is used.
    counters = Counter()
    w, _, _ = WORKER.bridge.run(job, WORKER.lanes["JB"].score, WORKER.lanes["JB"].outer, counters)
    assert w["tape"] == tape and w["hash"] == world["hash"]
    labels = Counter()
    for row in w["rows"]:
        concrete = row["menu"][row["action"]]
        if concrete.startswith("RestOption"):
            options = row["offers"]["rest"]
            idx = int(concrete.split("idx: ", 1)[1].split()[0])
            labels["rest_option_" + str(options[idx])] += 1
        if concrete.startswith("PickCardReward"):
            labels["card_reward_choices"] += 1
    labels["card_taken"] = sum(not q[3] for q in w["all_card_picks"])
    before = len([c for c in w["terminal_inventory"]["deck"] if c[1]])
    labels["final_upgraded_cards"] = before
    return labels


def prove(item):
    phase, ref = item
    packet = read(open_pin(ref))
    path = RAW_ROUTE / phase / "proof" / f'{packet["wave"]:03d}' / packet["arm"] / f'{packet["seeds"][0]}.json.gz'
    if path.exists():
        obj = read(path)
        assert obj["source"] == ref
        return pin(path), obj["summary"]
    summary, receipts = [], []
    for row in packet["rows"]:
        seed, data = row["seed"], row["result"]
        if "world" in row:
            world = row["world"]
            WORKER.verify_world(world, p.full(seed, infer=True, extended=True), data)
        record = collect_summary(seed, data)
        if data["verified"]:
            start = perf_counter()
            try:
                record["outside"] = outside(world, seed)
            except Exception:
                record["outside_failure"] = traceback.format_exc()
                WORKER.reset()
            record.update(outside_proof_s=perf_counter()-start, elites=data["proof"]["elites"],
                c_quotes=data["c_label_verified"], c_overrides=data["c_overrides"],
                c_labels=sum(len(q["samples"]) for q in data["c_receipts"]),
                act_proof_s=data["act_proof_s"], b_proof_s=data["b_proof_s"], c_proof_s=data["c_proof_s"],
                offer_rooms=dict(Counter(q["room"] for q in data["b_receipts"])),
                failed_samples=dict(Counter(r["failure"] for k in ("b_receipts", "c_receipts")
                                           for q in data[k] for r in q["samples"] if "failure" in r)))
        summary.append(record)
        receipts.append(dict(seed=seed, world=data.get("proof"), failure=data.get("failure"),
                             b=data.get("b_receipts", []), c=data.get("c_receipts", [])))
    save(path, dict(source=ref, summary=summary, receipts=receipts))
    return pin(path), summary


def analyze(rows, arms, waves):
    labels = ("damage", "gross_loss", "active_potions", "passive_fairy", "lizard_changes", "seconds", "queries",
              "b_overrides", "b_quotes", "b_samples", "c_quotes", "c_overrides", "c_labels", "physical", "search",
              "act_proof_s", "b_proof_s", "c_proof_s", "outside_proof_s", "elites")
    groups = {}
    for arm in arms:
        a = [x.get(arm, {}) for x in rows.values()]
        ok = [x for x in a if x.get("verified")]
        groups[arm] = dict(assigned=len(a), attempted=sum(bool(x) for x in a), verified=len(ok),
            status=dict(Counter(x.get("status", "Incomplete") for x in a)),
            clear=sum(x.get("clear", False) for x in ok), reached=sum(x.get("reached", False) for x in ok),
            deaths=dict(Counter(x["death_room"] or "Outside" for x in ok if x["status"] == "Death")),
            longest=max((x["longest"] for x in ok), default=0), invalid=sum(x["invalid"] for x in ok),
            resources={name: boss_resources(ok, name) for name in ("entry", "clear")},
            outside=combine(ok, "outside"), outside_missing=sum("outside_failure" in x for x in ok),
            offer_rooms=combine(ok, "offer_rooms"), sample_failures=combine(ok, "failed_samples"),
            **{k: sum(x.get(k, 0) for x in ok) for k in labels})
    contrasts = [("B2-NB", "B2"), ("B2-NBC", "B2-NB"), ("B2-NBC", "B2")] if len(arms) == 3 else [(arms[1], arms[0])]
    times = {a: sum(w["deployment"][a] for w in waves if w["complete"]) for a in arms}
    results = {}
    for a, b in contrasts:
        def prop(field):
            return clustered([(s, int(x.get(a, {}).get(field, False))-int(x.get(b, {}).get(field, False))) for s, x in rows.items()])
        both = [(s, x[a], x[b]) for s, x in rows.items() if all(x.get(m, {}).get("verified") for m in (a, b))]
        dclear = prop("clear")
        abort = lambda x: sum(groups[x]["status"].get(y, 0) for y in ("Truncated", "PolicyNavigationLoop"))
        new32 = sum(x["longest"] >= 32 and y["longest"] < 32 for _, x, y in both)
        cost = times[a]/times[b]-1 if times[b] else None
        baseline = "B2" if len(arms) == 3 else b
        load = times[a]/times[baseline]-1 if times[baseline] else None
        checks = dict(effect_lower_positive=dclear["ci"][0] is not None and dclear["ci"][0] > 0,
            verified=all(groups[m]["verified"] == len(rows) and not groups[m]["invalid"] for m in (a, b)),
            no_systematic_termination=abort(a)-abort(b) < 2 and not new32,
            wall_increase_ok=load is not None and load <= 0.10)
        results[a + "-" + b] = dict(clear=dclear, reached=prop("reached"),
            death_rescues=sum(x["status"] != "Death" and y["status"] == "Death" for _, x, y in both),
            death_added=sum(x["status"] == "Death" and y["status"] != "Death" for _, x, y in both),
            clear_rescues=sum(x["clear"] and not y["clear"] for _, x, y in both),
            clear_lost=sum(y["clear"] and not x["clear"] for _, x, y in both),
            loss=clustered([(s, x["damage"]-y["damage"]) for s, x, y in both]), new_32=new32,
            net_navigation_or_cap=abort(a)-abort(b), deployment_wall_change=cost, cost_reference=baseline,
            cost_change_vs_reference=load,
            checks=checks, meets_route_gate=all(checks.values()))
    return dict(arms=groups, deployment_wall_s=times, comparisons=results,
        complete_common=sum(all(x.get(k, {}).get("verified") and x[k]["status"] in ACT_TERMINAL for k in arms) for x in rows.values()),
        assigned=len(rows))


def combine(rows, name):
    total = Counter()
    for row in rows:
        total.update(row.get(name, {}))
    return dict(total)


def boss_resources(rows, cohort):
    values = []
    for rd in rows:
        row = rd["boss_resources"]
        if cohort == "entry" and row["boss_before"] is not None:
            values.append((row["boss_entry_hp"], *row["boss_before"]))
        if cohort == "clear" and rd["clear"] and row["boss_after"] is not None:
            values.append((row["boss_after_hp"], *row["boss_after"]))
    return dict(n=len(values), hp=mean(v[0] for v in values), max_hp=mean(v[1] for v in values),
                gold=mean(v[2] for v in values), relics=mean(len(v[3]) for v in values),
                potions=mean(len(v[4]) for v in values))


def run(phase, lanes, resume=False, cached_proof=False):
    eng = read(ROUTE / "engineering.json")
    assert eng["passed"] and eng["attempts"] == 48
    arms = ROUTES if phase == "act" else tuple(read(ROUTE / f"{phase}-design.json")["arms"])
    orders = ORDERS if phase == "act" else tuple(permutations(arms))
    first, count = DOMAINS[phase]
    seeds = sorted(range(first, first+count), key=lambda s: rank("chance22-"+phase, s))
    groups = [seeds[i:i+WAVE] for i in range(0, len(seeds), WAVE)]
    lock = ROUTE / f"{phase}-lock.json"
    plan = dict(isolation=isolation(), seeds=seeds, arms=arms, engineering=sha(ROUTE/"engineering.json"),
                build=sha(ROUTE/"build.json"), orders=[orders[i % len(orders)] for i in range(len(groups))],
                target=count, batch=WAVE, deployment_proof="independent after the timed batch", minimum=2048 if phase == "act" else count)
    if lock.exists():
        assert read(lock) == readback(plan)
    else:
        save(lock, plan)
    start, used = perf_counter(), cpu()
    waves, rows = [], {}
    progress = ROUTE / f"{phase}-progress.json"
    run_phase = phase
    if progress.exists():
        if not resume:
            raise FileExistsError("Use --resume to keep independently verified batches and measured clocks.")
        old=read(progress)
        attempt=1
        while (ROUTE/f"{phase}-interrupted-{attempt}.json").exists():
            attempt+=1
        save(ROUTE/f"{phase}-interrupted-{attempt}.json", old)
        run_phase=f"{phase}-resume-{attempt}"
        for w in old["waves"]:
            if not w["complete"]:
                break
            assert w["seeds"]==groups[len(waves)] and w["arms"]==list(plan["orders"][len(waves)])
            waves.append(w)
            rows.update({s:{} for s in w["seeds"]})
            for arm in w["arms"]:
                for ref in w["proof"][arm]:
                    for row in read(open_pin(ref))["summary"]:
                        rows[row["seed"]][arm]=row
    with ProcessPoolExecutor(lanes, initializer=initialize, initargs=(True,cached_proof)) as pool:
        list(pool.map(int, range(lanes*3)))
        for i, group in enumerate(groups[len(waves):], start=len(waves)):
            margin = max(210, 1.2 * max((w["wall"] for w in waves[-3:]), default=0))
            if time()+margin >= cutoff("assignment"):
                break
            tick = perf_counter()
            chunks = [group[j:j+CHUNK] for j in range(0, len(group), CHUNK)]
            w = dict(i=i, seeds=group, arms=plan["orders"][i], complete=False, deployment={}, execution={}, proof={},
                     cached_proof=cached_proof)
            rows.update({s: {} for s in group})
            waves.append(w)
            save(progress, dict(assigned=len(rows), waves=waves))
            for arm in w["arms"]:
                t = perf_counter()
                w["execution"][arm] = list(pool.map(play, ((run_phase, i, arm, chunk) for chunk in chunks)))
                w["deployment"][arm] = perf_counter()-t
                save(progress, dict(assigned=len(rows), waves=waves))
                print(phase, i, arm, len(group), round(w["deployment"][arm], 2), flush=True)
            t = perf_counter()
            unverified = []
            for arm in w["arms"]:
                proofs = list(pool.map(prove, ((run_phase, r) for r in w["execution"][arm])))
                w["proof"][arm] = [ref for ref, _ in proofs]
                for _, cohort in proofs:
                    for row in cohort:
                        rows[row["seed"]][arm] = row
                        if not row["verified"]:
                            unverified.append(dict(seed=row["seed"], arm=arm, status=row["status"], error=row.get("error")))
            w.update(complete=True, proof_s=perf_counter()-t, wall=perf_counter()-tick, unverified=unverified)
            save(progress, dict(assigned=len(rows), waves=waves))
            print(phase, "wave", i, "common", len(rows), "failures", len(unverified), "seconds", round(w["wall"], 2), flush=True)
    save(ROUTE / f"{phase}-results.json", dict(**analyze(rows, arms, waves), planned=count, lanes=lanes,
        allocation=sha(progress), wall_s=perf_counter()-start, cpu_s=cpu()-used))


def readback(obj):
    return p.orjson.loads(p.orjson.dumps(obj))


def calibrate_proof():
    build=read(ROUTE/"cached-proof-build.json")
    from paths22 import configure
    configure(RAW_ROUTE)
    phase=read(ROUTE/"act-progress.json")
    waves=[w for w in phase["waves"] if w["complete"]][:3]
    assert len(waves)==3
    clocks=Counter()
    examples=[]
    slow=Proof(open_pin(build["prior"]),False)
    fast=Proof(open_pin(build["binary"]),False)
    try:
        for i,wave in enumerate(waves):
            for arm in ("B2","B2-NBC"):
                j=i*(len(wave["execution"][arm])//3)
                raw=read(open_pin(wave["execution"][arm][j]))
                audited=read(open_pin(wave["proof"][arm][j]))
                for a,b in zip(raw["rows"][:3],audited["receipts"][:3],strict=True):
                    seed=a["seed"]
                    assert seed==b["seed"] and b["world"]
                    tape=a["world"]["tape"]
                    entries={e[0]:dict(floor=e[1],enc=e[2],room=e[3],boss=e[4]) for e in b["world"]["entries"]}
                    request=[]
                    hashes=[]
                    for name in ("b","c"):
                        for q in b[name]:
                            root=make_root(fight_job(seed,tape[:q["step"]],entries[q["entry"]]),tape[:q["step"]])
                            for sample in q["samples"]:
                                proof=proof_job(root,sample)
                                if proof is not None:
                                    request.append(proof)
                                    hashes.append(sample["proof"]["sha256"])
                    result={}
                    order=(("slow",slow),("fast",fast)) if seed%2==0 else (("fast",fast),("slow",slow))
                    for label, proof in order:
                        t=perf_counter()
                        result[label]=proof.check(request)
                        clocks[label]+=perf_counter()-t
                    assert result["slow"]==result["fast"],(arm,seed)
                    assert [digest(q) for q in result["fast"]]==hashes,(arm,seed)
                    examples.append(dict(seed=seed,arm=arm,verified=len(request)))
    finally:
        slow.close()
        fast.close()
    n=sum(q["verified"] for q in examples)
    assert n>=500 and {q["arm"] for q in examples if q["verified"]}=={"B2","B2-NBC"}
    passed=clocks["fast"]<0.78*clocks["slow"]
    save(ROUTE/"cached-proof-acceptance.json",dict(passed=passed,samples=n,binary=build["binary"],
        compared=examples,wall_s=clocks,same_receipts=True,admission="at least 22 percent native proof reduction"))
    print("cached proof",passed,n,dict(clocks),flush=True)


def batch_summaries(ref):
    with gzip.open(open_pin(ref), "rb") as f:
        head = bytearray()
        marker = b',"receipts":'
        while marker not in head:
            new = f.read(16384)
            if not new:
                raise ValueError(f"Missing proof batch receipt field in {ref['path']}")
            head.extend(new)
        return p.orjson.loads(bytes(head.partition(marker)[0]) + b"}")["summary"]


def audit_termination(phase, focused=False):
    plan=read(ROUTE/f"{phase}-progress.json")
    published=read(ROUTE/f"{phase}-results.json")
    review={a for a,r in published["arms"].items() if r["longest"]>=32 or
            any(s not in ACT_TERMINAL for s in r["status"])}
    runs={}
    selected=set()
    for wave in plan["waves"]:
        if not wave["complete"]:
            continue
        seeds=set()
        for a,files in wave["proof"].items():
            if a not in review:
                continue
            for f in files:
                for r in batch_summaries(f):
                    if r["status"] not in ACT_TERMINAL or r.get("longest",0)>=32:
                        seeds.add(r["seed"])
        if not seeds:
            continue
        for arm,files in wave["execution"].items():
            for f in files:
                batch=read(open_pin(f))
                for r in batch["rows"]:
                    if r["seed"] in seeds:
                        runs[r["seed"],arm]=(r,f)
        selected.update(seeds)
    evidence=[]
    if runs:
        runtime=RouteSession()
        try:
            for (seed,arm),(old,ref) in sorted(runs.items()):
                if "world" not in old:
                    evidence.append(dict(arm=arm,seed=seed,source=ref,failure=old["result"].get("failure")))
                    continue
                world,result=runtime.world(seed,arm,trace=True)
                assert result["verified"],result.get("failure")
                assert world["tape"]==old["world"]["tape"] and world["hash"]==old["world"]["hash"]
                settled_end=max((f["entry_step"]+len(f["actions"]) for f in world["settled"]),default=0)
                after=[q for q in world["search_log"] if q["step"]>=settled_end]
                streak=peak=0
                for q in after:
                    selected_route=q.get("chance_override",q.get("chosen"))
                    wins={i for i,o in enumerate(q["options"]) if o["end"].get("terminal") and o["end"]["hp"]>0}
                    streak=streak+1 if selected_route is not None and wins and selected_route not in wins else 0
                    peak=max(peak,streak)
                path=RAW_ROUTE/phase/("termination-focused" if focused else "termination")/f"{seed}-{arm}.json.gz"
                save(path,dict(source=ref,world=result))
                prior_peak=max((f["longest"] for f in result["terminal"]),default=0)
                evidence.append(dict(seed=seed,arm=arm,status=result["status"],file=pin(path),source=ref,
                    steps=result["steps"],settled_longest=prior_peak,unsettled_longest=peak,longest=max(peak,prior_peak),
                    unfinished_queries=len(after),last_entry=result["proof"]["entries"][-1] if result["proof"]["entries"] else None))
        finally:
            runtime.close()
    name=phase+"-termination"+("-focused" if focused else "")
    save(ROUTE/f"{name}.json",dict(source=sha(ROUTE/f"{phase}-progress.json"),worlds=sorted(selected),rows=evidence))
    print("termination audit",phase,len(selected),"worlds",flush=True)


def host_profile_case(spec):
    before=read(open_pin(spec["file"]))
    seed=spec["seed"]
    rows={}
    for name in ORDERS[seed%len(ORDERS)]:
        _,data=WORKER.world(seed,name,trace=True)
        assert data["verified"],data.get("failure")
        original=before["arms"][name]
        parity(original,data)
        assert [[q[k] for k in ("step","estimates","chosen")] for q in data["c_receipts"]]==[
                [q[k] for k in ("step","estimates","chosen")] for q in original["c_receipts"]]
        native=Counter()
        for kind in ("b","c"):
            for q in data[kind+"_receipts"]:
                for sample in q["samples"]:
                    native.update({kind+"_"+k:v for k,v in sample["native_profile"].items()})
        rows[name]=dict(verified=True,live_wall_s=data["wall_s"],host=data["host"],native=native,
            b_roots=len(data["b_receipts"]),c_roots=len(data["c_receipts"]),
            physical_proof_s=data["act_proof_s"],conditional_proof_s=data["conditional_proof_s"])
    return dict(source=spec["file"],seed=seed,arms=rows)


def host_profile(lanes):
    study=read(ROUTE/"engineering.json")
    start=perf_counter()
    with ProcessPoolExecutor(lanes,initializer=initialize,initargs=(False,True,True)) as pool:
        results=list(pool.map(host_profile_case,study["rows"]))
    counts={a:Counter() for a in ROUTES}
    for row in results:
        for a,r in row["arms"].items():
            counts[a].update({k:v for k,v in r["host"].items() if isinstance(v,(int,float))})
            counts[a].update(live_wall_s=r["live_wall_s"],physical_proof_s=r["physical_proof_s"],
                conditional_proof_s=r["conditional_proof_s"],b_roots=r["b_roots"],c_roots=r["c_roots"])
            counts[a].update(r["native"])
    save(ROUTE/"host-profile.json",dict(source=sha(ROUTE/"engineering.json"),scope="already opened engineering worlds",
        exact_trajectory_and_score_parity=True,rows=results,counts=counts,wall_s=perf_counter()-start))


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("phase", choices=("pilot", "act", "direct", "direct-nb", "calibrate-proof", "host-profile",
                                      "act-termination", "direct-termination", "direct-nb-termination"))
    cli.add_argument("--lanes", type=int, default=12)
    cli.add_argument("--resume", action="store_true")
    cli.add_argument("--cached-proof", action="store_true")
    cli.add_argument("--focused", action="store_true")
    args = cli.parse_args()
    if args.phase == "pilot":
        pilot(args.lanes)
    elif args.phase == "calibrate-proof":
        calibrate_proof()
    elif args.phase == "host-profile":
        host_profile(args.lanes)
    elif args.phase.endswith("-termination"):
        audit_termination(args.phase.removesuffix("-termination"),args.focused)
    else:
        run(args.phase, args.lanes, args.resume, args.cached_proof)
