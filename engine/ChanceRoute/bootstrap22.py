"""Freeze new common C endpoints, produce OLD/NEW proofs, and collect guarded G/N."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from multiprocessing.util import Finalize
from statistics import fmean
from time import perf_counter, time
import traceback

from paths22 import BOOT, CLOCK, DOMAINS, HERE, RAW_BOOT, REPO, ROUTE, cutoff, isolation, open_pin, pin, read, save, sha
from chance_analyze import clustered
from chance_design import rank
from chance_runtime import Proof
from estimate import compare_candidate, sample
from guard import cpu
from metrics21 import inventory
from native21 import ACT_TERMINAL, HARD, TERMINAL
from native22 import RouteSession, digest, fight_job, p
from pipeline import Lane

spec = spec_from_file_location("temp2a_public_selection", HERE.with_name("TemporalProduction") / "selection.py")
temp2a_selection = module_from_spec(spec)
spec.loader.exec_module(temp2a_selection)
endpoint_delta = temp2a_selection.endpoint_delta

RUNNER = None
LAYER = None
ROOMS = ("Elite", "Boss")


def initialize(layered):
    global RUNNER, LAYER
    RUNNER = RouteSession(RAW_BOOT)
    RUNNER.lanes["OLD"] = Lane("O96", "compact")
    Finalize(None, RUNNER.close, exitpriority=25)
    if layered:
        LAYER = Proof(open_pin(read(BOOT / "layered-build.json")["binary"]), False)
        Finalize(None, LAYER.close, exitpriority=24)


def identity():
    old = read(REPO / "experiments/m1-rep-12h-night/protocol.json")["assets"]
    assert old["value"] == p.PIN["old_value"]
    route = read(REPO / "experiments/m1-rep-17-capacity-1e/first/act1-route-policy.json")
    pins = dict(old=old["value"], actor=old["combat"], outside=route["outside"]["outside"], cards=route["outside"]["card_rewards"],
                current=route["hard"], normal=route["jb"])
    for ref in pins.values():
        open_pin(ref)
    return dict(pins=pins, domains=isolation(), build=sha(ROUTE/"build.json"), stop=32,
                source="GB2 fail-closed full Act I", old="U5313 + historic C + O96",
                new="GB2 fail-closed Hard continuation with B40@98304, P-A/K2/>1HP and 32 refusals",
                world="v0.113.0 A10 Ironclad NoSL",
                boundary="first post-enemy pre-player/pre-draw C from a deterministically certified path",
                cutoff=CLOCK)


def candidate_group(q, actual, four):
    if not q["has_reference"] or "chosen" not in q or "ending_recovery" in q:
        return None
    deployed, values, options = q["chosen"], q["scores"], q["options"]
    anchor = options[deployed]
    path = anchor["actions"]
    if anchor["end"].get("terminal") or actual[q["step"]:q["step"]+len(path)] != path:
        return None
    distinct = {digest(anchor["end"])}
    physical = {tuple(path)}
    others = []
    for i in sorted(range(len(options)), key=lambda j: (abs(values[j]-values[deployed]), j)):
        option = options[i]
        if option["end"].get("terminal"):
            continue
        key, acts = digest(option["end"]), tuple(option["actions"])
        if key in distinct or acts in physical:
            continue
        distinct.add(key)
        physical.add(acts)
        resource, mechanism = endpoint_delta(anchor["end"], option["end"])
        others.append((i, resource, mechanism))
    if len(others) < (3 if four else 1):
        return None
    keep = [("deployed", deployed, 0, 0), ("near", *others.pop(0))]
    if others:
        wide = max(others, key=lambda x: (x[1]+2*x[2], x[2], -abs(values[x[0]]-values[deployed]), -x[0]))
        others.remove(wide)
        keep.append(("diverse", *wide))
    if others:
        extra = max(others, key=lambda x: (x[2], x[1], -abs(values[x[0]]-values[deployed]), -x[0]))
        keep.append(("extra", *extra))
    return [dict(id=name, path=options[i]["actions"], endpoint=options[i]["end"], family="D96",
                 index=i, b40=values[i], resource=resource, mechanism=mechanism) for name,i,resource,mechanism in keep]


def screens(world, four):
    seed, tape = world["world"], world["tape"]
    queries = world["search_log"]
    by_room = defaultdict(list)
    for f in world["settled"]:
        if f["room"] not in HARD:
            continue
        start, end = f["entry_step"], f["entry_step"]+len(f["actions"])
        boundaries = {s: c for s, c in f["cs"]}
        occupied = set()
        used_tapes = set()
        for q in queries:
            if not start <= q["step"] < end:
                continue
            candidates = candidate_group(q, tape, four)
            if not candidates:
                continue
            first = candidates[0]
            step_c = q["step"]+len(first["path"])-1
            if step_c in occupied or boundaries.get(step_c) != first["endpoint"]:
                continue
            physical={tuple(tape[:q["step"]]+r["path"]) for r in candidates}
            if four and physical & used_tapes:
                continue
            used_tapes.update(physical)
            occupied.add(step_c)
            root = dict(id=f'{seed}:{start}:{q["step"]}', seed=seed, room=f["room"], enc=f["enc"],
                        start=start, step=q["step"], natural_step=step_c,
                        job=fight_job(seed,tape[:q["step"]],f), candidates=candidates,
                        deck=[world["cards"][i] for i in f["deck"]])
            if four:
                root["natural"] = dict(hp=f["hp"], victory=f["win"], tape=[a[1] for a in f["actions"]],
                                       terminal=f["after"], potions=f["potions"], cs=f["cs"])
            by_room[f["room"]].append(root)
            if len(occupied) == 12:
                break
    return by_room


def restore_natural_boundaries(world):
    """The independent whole-act verifier interns cards into the local proof ledger."""
    cards=world["cards"]
    for f in world["settled"]:
        for _,c in f["cs"]:
            for zone in ("hand","play","discard","exhaust","top","bottom"):
                c[zone]=[cards[i] for i in c[zone]]
            c["bag"]=[[cards[i],n] for i,n in c["bag"]]


def boundary_proofs(root):
    jobs = [dict(root["job"], search=False, open=True, paired_audit=c["path"], chance_first_c=True)
            for c in root["candidates"]]
    receipts = RUNNER.proof.check(jobs)
    verified = []
    for candidate, row in zip(root["candidates"], receipts, strict=True):
        ok = row["status"] == "verified_first_c" and row["board"] == candidate["endpoint"]
        ok = ok and row["step"] == len(candidate["path"])-1
        verified.append(dict(id=candidate["id"], pass_=ok, row=row))
    return verified


def source_case(item):
    area, seed = item
    dest = RAW_BOOT / area / "sources" / f"{seed}.json.gz"
    if dest.exists():
        return pin(dest), read(dest)["summary"]
    t = perf_counter()
    try:
        world, data = RUNNER.world(seed, "GB2")
        assert data["verified"], data.get("failure")
        assert not data["invalid"]
        restore_natural_boundaries(world)
        status = world["status"]
        candidates = screens(world, area == "production") if status in ACT_TERMINAL else {}
        summary = dict(seed=seed, status=status, verified=True, groups={k: len(v) for k,v in candidates.items()},
            guards=sum(f["forced"] for f in data["terminal"]), queries=data["queries"], physical=data["steps"],
            b_samples=data["b_conditional_samples"], b_applied=data["b_overrides"],
            conditional_proof_s=data["conditional_proof_s"], act_proof_s=data["act_proof_s"], source_s=data["wall_s"],
            rejected=dict(Counter(x["failure"] for q in data["b_receipts"] for x in q["samples"] if "failure" in x)),
            max_declines=max((f["longest"] for f in data["terminal"]),default=0))
        content = dict(summary=summary, proof=data["proof"], candidates=candidates, runtime_guard=data["terminal"],
            tape=world["tape"], cards=world["cards"], b=data["b_receipts"], native=world["settled"],
            source_policy="GB2", ending_rule="32 certified-win refusals", conditional="paired public native cache")
    except Exception:
        summary = dict(seed=seed, verified=False, status="EngineeringFailure", failure=traceback.format_exc())
        content = dict(summary=summary)
        RUNNER.reset()
    summary["wall_s"] = perf_counter()-t
    save(dest, content)
    return pin(dest), summary


def freeze_sources(lanes):
    safety = read(BOOT / "safety.json")
    assert safety["passed"]
    start, count = DOMAINS["diagnosis"]
    order = sorted(range(start, start+count), key=lambda s: rank("bootstrap0-diagnosis-source", s))
    chosen = {k: [] for k in ROOMS}
    references, faults = [], []
    clock = perf_counter()
    with ProcessPoolExecutor(lanes, initializer=initialize, initargs=(False,)) as pool:
        for i in range(0, len(order), 32):
            if time()+420 >= cutoff("assignment"):
                break
            for ref, s in pool.map(source_case, (("diagnosis-r2", seed) for seed in order[i:i+32])):
                references.append(ref)
                if not s["verified"] or s["status"] not in ACT_TERMINAL:
                    faults.append(s)
                    continue
                content = read(open_pin(ref))
                eligible = [k for k in ROOMS if content["candidates"].get(k) and len(chosen[k]) < 64]
                if eligible:
                    room = min(eligible, key=lambda k: (len(chosen[k]), rank("bootstrap0-room", k, s["seed"])))
                    root = min(content["candidates"][room], key=lambda r: rank("bootstrap0-diagnosis-root", r["id"]))
                    chosen[room].append(dict(root, source=ref))
            print("diagnosis sources", len(references), {k:len(v) for k,v in chosen.items()}, flush=True)
            if any(not f["verified"] for f in faults) or min(map(len, chosen.values())) >= 64:
                break
    n = min(map(len, chosen.values()))
    rows = [r for pair in zip(*(chosen[k][:n] for k in ROOMS),strict=True) for r in pair]
    keys = {r["id"]:{split:[sample(r, "bootstrap0-"+split, i) for i in range(16)]
                     for split in ("selection", "recheck")} for r in rows}
    assert len({r["seed"] for r in rows}) == len(rows) and len({x for k in keys.values() for xs in k.values() for x in xs}) == 32*len(rows)
    plan = BOOT / "diagnosis-plan-r2.json.gz"
    save(plan, dict(identity=identity(), chosen=rows, keys=keys, safety=sha(BOOT/"safety.json"), references=references,
                    stopped_on=[f for f in faults if not f["verified"]], failures=faults, per_room=n, wall_s=perf_counter()-clock))
    assert n and not any(not f["verified"] for f in faults)


def decision_copy(root):
    original, _ = RUNNER.run(dict(root["job"], audit_capture=True, audit_root_public=True, one_step=True), "OLD")
    return original["audit_root_public"]


def trial(root, candidate, key, policy, public, second=True):
    job = root["job"]
    request = dict(job, audit_force=candidate["path"], audit_root_public=True)
    if key is not None:
        request.update(audit_snapshot=0, paired_sample=key)
    w, info = RUNNER.run(request, policy)
    assert w["audit_root_public"] == public
    row = dict(policy=policy, key=key, candidate=candidate["id"], status=w["status"], steps=w["steps"],
               wall_s=info["wall_s"], native=info["native_profile"], b_count=info["b_conditional_samples"],
               guards=sum(q["forced"] for q in info["terminal"]), verified=False)
    if w["status"] not in TERMINAL or len(w["settled"]) != 1:
        row["failure"] = w["status"]
        return row,None,[]
    f, = w["settled"]
    compare_candidate(candidate, f, w["search_log"])
    assert all(q["step"] >= len(candidate["path"]) for q in w["search_log"])
    actual = [a[1] for a in f["actions"]]
    proof = dict(job, search=False, open=True, paired_sample=key, paired_audit=actual)
    b = []
    if policy == "NEW" and second:
        for q in info["b_receipts"]:
            if q["applied"]:
                log = next(m for m in w["search_log"] if m["step"] == q["step"])
                guard = log.get("ending_recovery")
                path = log["options"][guard["executed"]]["actions"] if guard else q["path"]
                assert actual[q["step"]:q["step"]+len(path)] == path
            for r in q["samples"]:
                if "failure" in r:
                    b.append((r,None))
                else:
                    inner = dict(job, search=False, open=True, chance_first_c=True, paired_audit=[a[1] for a in r["actions"]])
                    if key is None:
                        inner.update(prefix=job["prefix"]+actual[:q["step"]],paired_sample=r["key"])
                    else:
                        inner.update(paired_sample=key, paired_layer_key=r["key"], paired_layer_prefix=actual[:q["step"]])
                    b.append((r,inner))
    row.update(hp=f["hp"], win=f["win"], settlement=f, resources=inventory(f), b_override=info["b_overrides"],
               terminal=info["terminal"], optional_b_receipts=info["b_receipts"])
    return row,proof,b


def verify(batch, nested):
    start = perf_counter()
    proof_jobs = [(r,pf) for r,pf in batch if pf is not None]
    proofs = RUNNER.proof.check([q for _,q in proof_jobs])
    for (row,_), proof in zip(proof_jobs,proofs,strict=True):
        f = row["settlement"]
        assert proof["status"] == "verified" and proof["actions"] == [a[2] for a in f["actions"]]
        assert all(proof[k] == f[k] for k in ("hp", "win", "entry", "potions", "after", "cs"))
        row.update(verified=True, proof=digest(proof))
    inner = [(r,pf) for r,pf in nested if pf is not None]
    if inner:
        RUNNER.audit.proof = LAYER if inner[0][1].get("paired_layer_key") is not None else RUNNER.proof
        try:
            RUNNER.audit.verify(inner)
        finally:
            RUNNER.audit.proof = RUNNER.proof
        assert all(r["verified"] for r,_ in inner), "independent secondary public samples must bind"
    return dict(seconds=perf_counter()-start, actual=len(proof_jobs), nested=len(inner), nested_rejected=len(nested)-len(inner))


def diagnosis_case(item):
    global LAYER
    root, keys, start, length, tier = item
    file = RAW_BOOT / "diagnosis" / tier / (root["id"].replace(":", "-")+".json.gz")
    if file.exists():
        obj = read(file)
        assert obj["root"]["id"] == root["id"] and obj["tier"] == tier
        return pin(file), obj["summary"]
    tick = perf_counter()
    obj = dict(root=root, keys=keys, tier=tier)
    try:
        proofs = boundary_proofs(root)
        obj["boundary_proofs"] = proofs
        assert all(r["pass_"] for r in proofs), "deterministic first C rejected"
        public = decision_copy(root)
        obj["public"] = public
        batches = {}
        stats = {}
        for split, seq in keys.items():
            batch, nested = [], []
            for index in range(start,start+length):
                for c in root["candidates"]:
                    for policy in (("OLD","NEW") if index%2==0 else ("NEW","OLD")):
                        row,pf,b = trial(root,c,seq[index],policy,public)
                        row["index"] = index
                        batch.append((row,pf))
                        nested.extend(b)
            stats[split] = verify(batch,nested)
            batches[split] = [r for r,_ in batch]
        obj.update(batches=batches, proofs=stats)
        summary = dict(root=root["id"], verified=True, room=root["room"],
                       qualified=all(r["verified"] for batch in batches.values() for r in batch),
                       proofs=sum(x["actual"] for x in stats.values()), nested=sum(x["nested"] for x in stats.values()),
                       rejected=sum(x["nested_rejected"] for x in stats.values()),
                       slot_failures=dict(Counter(r["failure"] for batch in batches.values() for r in batch if "failure" in r)))
    except Exception:
        summary=dict(root=root["id"], room=root["room"], verified=False, failure=traceback.format_exc())
        print(summary["failure"][-2400:],flush=True)
        RUNNER.reset()
        if LAYER is not None:
            try:
                LAYER.close()
            except OSError:
                pass
            LAYER = Proof(open_pin(read(BOOT / "layered-build.json")["binary"]), False)
            Finalize(None, LAYER.close, exitpriority=24)
    summary["wall_s"] = perf_counter()-tick
    obj["summary"] = summary
    save(file,obj)
    return pin(file),summary


def run_diagnosis(tier, lanes, pilot_only):
    root_plan = BOOT/"diagnosis-plan-r2.json.gz"
    plan = read(root_plan)
    assert plan["chosen"] and not plan["stopped_on"]
    name="pilot" if pilot_only else tier
    assert not (BOOT/f"diagnosis-{name}.json").exists()
    begin, used = perf_counter(), cpu()
    s = 0 if tier=="base" else 8
    refs, summary = [], []
    roster=plan["chosen"][:4] if pilot_only else plan["chosen"]
    with ProcessPoolExecutor(lanes, initializer=initialize, initargs=(True,)) as pool:
        for i in range(0,len(roster),8):
            if time()+max(300,2*max((r["wall_s"] for r in summary[-8:]),default=0)) >= cutoff("assignment"):
                break
            chunk=roster[i:i+8]
            for ref,r in pool.map(diagnosis_case,((r,plan["keys"][r["id"]],s,8,tier) for r in chunk)):
                refs.append(ref)
                summary.append(r)
            print("diagnosis",name,len(refs),len(roster),sum(r["verified"] for r in summary),flush=True)
            save(BOOT/f"diagnosis-{name}-progress.json", dict(files=refs, summary=summary))
    save(BOOT/f"diagnosis-{name}.json",dict(plan=sha(root_plan),tier=tier,files=refs,summary=summary,
        planned=len(roster), allocated=len(refs), certified=sum(x.get("qualified",False) for x in summary),
        wall_s=perf_counter()-begin,cpu_s=cpu()-used,lanes=lanes))
    if pilot_only:
        assert len(summary)==4 and all(x.get("qualified",False) for x in summary)


def production_world(seed):
    ref, source=source_case(("production",seed))
    file=RAW_BOOT/"production"/"inventory"/f"{seed}.json.gz"
    if file.exists():
        return pin(file),read(file)["summary"]
    start=perf_counter()
    obj=dict(source=ref,source_summary=source)
    try:
        if not source["verified"] or source["status"] not in ACT_TERMINAL:
            save(file,dict(obj,groups=[],N=[],summary=dict(source,group_count={},n_count={},inventory=False)))
            return pin(file),read(file)["summary"]
        raw=read(open_pin(ref))
        groups, later, rejected = [],[],[]
        for label,roots in raw["candidates"].items():
            for root in roots:
                proof=boundary_proofs(root)
                if not all(r["pass_"] for r in proof):
                    raise AssertionError(f'{root["id"]} native first C mismatch')
                public=decision_copy(root)
                data=[]
                nested=[]
                trials=[]
                for branch in root["candidates"][1:]:
                    row,pf,b=trial(root,branch,None,"NEW",public)
                    trials.append((row,pf))
                    data.append(row)
                    nested.extend(b)
                verify(trials,nested)
                if not all(r["verified"] for r in data):
                    rejected.append(dict(root=root["id"],status=[r["status"] for r in data],rows=data))
                    continue
                common=dict(id=root["id"], room=label, enc=root["enc"], root=root, public=public, proof=proof,
                            alternatives=data, source_policy="GB2", continuation="GB2 Hard", label="verified real terminal HP")
                groups.append(common)
                for row in data:
                    f=row["settlement"]
                    for step,state in f["cs"][1:]:
                        later.append(dict(room=label,enc=root["enc"],deck=root["deck"],C=state,step=step,
                                          hp=row["hp"], root=root["id"], candidate=row["candidate"], provenance="counterfactual later C"))
        covered={(g["root"]["start"],g["root"]["natural_step"]) for g in groups}
        natural=[]
        for f in raw["native"]:
            deck=[raw["cards"][i] for i in f["deck"]]
            for step,state in f["cs"]:
                if (f["entry_step"],step) not in covered:
                    natural.append(dict(room=f["room"],enc=f["enc"],deck=deck,C=state,step=step,hp=f["hp"],
                                        entry=f["entry_step"],provenance="actual natural C"))
        samples=natural+later
        summary=dict(source,group_count=dict(Counter(g["room"] for g in groups)),n_count=dict(Counter(n["room"] for n in samples)),
                     natural=len(natural),later=len(later),group_failures=len(rejected),inventory=True,
                     failed_status=dict(Counter(st for g in rejected for st in g["status"] if st not in TERMINAL)),
                     branch_samples=sum(r["b_count"] for g in groups for r in g["alternatives"]),
                     branch_guard=sum(r["guards"] for g in groups for r in g["alternatives"]),
                     enc=dict(Counter(g["enc"] for g in groups)),decks=sorted({digest(g["root"]["deck"]) for g in groups}),
                     relics=sorted({r[0] for g in groups for r in g["root"]["candidates"][0]["endpoint"]["relics"]}),
                     inventory_s=perf_counter()-start)
        obj.update(groups=groups,N=samples,summary=summary,rejected=rejected)
    except Exception:
        summary=dict(source,verified=False,inventory=False,inventory_failure=traceback.format_exc())
        obj.update(summary=summary,groups=[],N=[])
        print(summary["inventory_failure"][-2100:],flush=True)
        RUNNER.reset()
    save(file,obj)
    return pin(file),summary


def run_production(lanes):
    safety=read(BOOT/"safety.json")
    assert safety["passed"]
    domain,count=DOMAINS["production"]
    order=sorted(range(domain,domain+count),key=lambda s:rank("bootstrap0-production",s))
    cap=BOOT/"production-allocation.json"
    clock,used=perf_counter(),cpu()
    files,summaries,waves=[],[],[]
    groups=Counter()
    target=128
    with ProcessPoolExecutor(lanes,initializer=initialize,initargs=(False,)) as pool:
        for i in range(0,len(order),32):
            if i>=target or time()+max(400,2*max((w["s"] for w in waves[-2:]),default=0))>=cutoff("assignment"):
                break
            tick=perf_counter()
            wave=list(pool.map(production_world,order[i:i+32]))
            for r,s in wave:
                files.append(r)
                summaries.append(s)
                groups.update(s.get("group_count",{}))
            waves.append(dict(n=len(files),s=perf_counter()-tick,groups=dict(groups)))
            save(BOOT/"production-progress.json",dict(files=files,waves=waves))
            unsafe=[x for x in summaries if not x["verified"] or x.get("group_failures",0)>=2 or
                    x["status"] not in ACT_TERMINAL and x["status"]!="Truncated"]
            truncations=[x for x in summaries if x["status"]=="Truncated"]
            if len(truncations)>=2:
                unsafe.extend(truncations)
            print("production",len(files),target,dict(groups),"unsafe",len(unsafe),flush=True)
            if unsafe:
                break
            if len(files)==128:
                rate=sum(groups.values())/max(1,perf_counter()-clock)
                rate_per_world=sum(groups.values())/128
                remaining=cutoff("assignment")-time()-400
                choices=[n for n in (256,384,512,768,1024) if (n-128)*rate_per_world/max(rate,.01)*1.18<remaining]
                target=min((n for n in choices if n*rate_per_world>=2048),default=max(choices,default=128))
                if target*rate_per_world<3500 and choices:
                    larger=[n for n in choices if n*rate_per_world<=4400]
                    target=max((target,*larger))
                save(cap,dict(safety=sha(BOOT/"safety.json"),identity=identity(),target_worlds=target,
                    planned=order[:target],pilot_groups=dict(groups),rate=rate,groups_per_world=rate_per_world,
                    remaining_s=remaining,lanes=lanes))
            if i+32>=128 and sum(groups.values())>=4096:
                break
    totals=Counter()
    enc=Counter()
    for s in summaries:
        totals.update(s.get("n_count",{}))
        enc.update(s.get("enc",{}))
    save(BOOT/"production-results.json",dict(planned=target,complete=len(files),files=files,summaries=summaries,waves=waves,
        groups=dict(groups),N=dict(totals),enc=enc,distinct_decks=len({d for s in summaries for d in s.get("decks",[])}),
        distinct_relics=len({r for s in summaries for r in s.get("relics",[])}),
        healthy=sum(s["verified"] and s["status"] in ACT_TERMINAL for s in summaries),
        wall_s=perf_counter()-clock,cpu_s=cpu()-used,lanes=lanes))


def production_smoke():
    assert read(BOOT/"safety.json")["passed"]
    lo,n=DOMAINS["production"]
    seeds=sorted(range(lo,lo+n),key=lambda s:rank("bootstrap0-production",s))[:4]
    t=perf_counter()
    with ProcessPoolExecutor(2,initializer=initialize,initargs=(False,)) as pool:
        rows=list(pool.map(production_world,seeds))
    counts=Counter()
    for _,x in rows:
        counts.update(x.get("group_count",{}))
    passed=all(x["verified"] and x["inventory"] for _,x in rows) and bool(counts)
    save(BOOT/"production-smoke.json",dict(passed=passed,seeds=seeds,files=[f for f,_ in rows],
        summary=[s for _,s in rows],groups=counts,seconds=perf_counter()-t))
    print("production smoke",passed,dict(counts),flush=True)
    assert passed


def matched_cost_case(item):
    group,ref=item
    root=group["root"]
    start=perf_counter()
    public=decision_copy(root)
    assert public==group["public"]
    results={}
    order=("OLD","NEW") if rank("bootstrap0-matched-order",root["id"])[0]%2 else ("NEW","OLD")
    for policy in order:
        begin=perf_counter()
        batch,nested=[],[]
        for candidate in root["candidates"]:
            row,pf,b=trial(root,candidate,None,policy,public)
            batch.append((row,pf))
            nested.extend(b)
        produce=perf_counter()-begin
        proofs=verify(batch,nested)
        assert all(row["verified"] for row,_ in batch)
        if policy=="NEW":
            reference={r["candidate"]:r for r in group["alternatives"]}
            for row,_ in batch:
                c=row["candidate"]
                if c in reference:
                    assert row["settlement"]==reference[c]["settlement"]
                else:
                    expected=root["natural"]["tape"][root["step"]-root["start"]:]
                    assert row["hp"]==root["natural"]["hp"] and [x[1] for x in row["settlement"]["actions"]]==expected
        results[policy]=dict(produce_s=produce,proofs=proofs,rows=[row for row,_ in batch])
    dest=RAW_BOOT/"production"/"matched-cost"/(root["id"].replace(":","-")+".json.gz")
    save(dest,dict(group=group["id"],source=ref,results=results))
    return dict(file=pin(dest),root=root["id"],room=root["room"],s=perf_counter()-start,
                produce={k:r["produce_s"] for k,r in results.items()},proof={k:r["proofs"]["seconds"] for k,r in results.items()})


def matched_cost(lanes):
    progress=BOOT/"production-progress.json"
    raw=read(progress)
    assert len(raw["files"])>=32 and time()+600<cutoff("assignment")
    options=defaultdict(list)
    for ref in raw["files"][:32]:
        for g in read(open_pin(ref))["groups"]:
            options[g["room"]].append((g,ref))
    roster=[]
    used=set()
    for room in ROOMS:
        selected=[]
        for g,ref in sorted(options[room],key=lambda x:rank("bootstrap0-matched-cost",x[0]["id"])):
            seed=g["root"]["seed"]
            if seed not in used:
                selected.append((g,ref))
                used.add(seed)
            if len(selected)>=8:
                break
        assert len(selected)==8
        roster.append(selected)
    plan=BOOT/"matched-cost-lock.json"
    save(plan,dict(world="unmodified deterministic input at the frozen C route",manifest=sha(progress),
        rules="eight groups per room, distinct source worlds, chosen by hash",
        selections=[dict(id=g["id"],source=ref) for grp in roster for g,ref in grp]))
    tick,used_cpu=perf_counter(),cpu()
    with ProcessPoolExecutor(lanes,initializer=initialize,initargs=(False,)) as pool:
        rows=list(pool.map(matched_cost_case,(row for pair in zip(*roster,strict=True) for row in pair)))
    save(BOOT/"matched-cost.json",dict(plan=sha(plan),rows=rows,groups=len(rows),lanes=lanes,
                                      wall_s=perf_counter()-tick,cpu_s=cpu()-used_cpu))


def hidden_check():
    global RUNNER
    roots_file=BOOT/"diagnosis-plan-r2.json.gz"
    roots=read(roots_file)["chosen"][:8]
    selection=[dict(id=r["id"],move="near",condition=sample(r,"bootstrap0-hidden-observed",0),
                    perturb=sample(r,"bootstrap0-hidden-original",0)) for r in roots]
    save(BOOT/"hidden-lock.json",dict(source=sha(roots_file),choices=selection))
    RUNNER=RouteSession(RAW_BOOT)
    RUNNER.lanes["OLD"]=Lane("O96","compact")
    reports=[]
    try:
        for root, design in zip(roots,selection,strict=True):
            public=decision_copy(root)
            candidate=next(c for c in root["candidates"] if c["id"]==design["move"])
            obs={}
            for policy in ("OLD","NEW"):
                pair=[]
                for before in (None,design["perturb"]):
                    req=dict(root["job"],audit_snapshot=0,audit_root_public=True,audit_force=candidate["path"],
                             paired_sample=design["condition"],paired_scramble_first=before,chance_events=True)
                    w,r=RUNNER.run(req,policy)
                    assert w["audit_root_public"]==public and w["status"] in TERMINAL and len(w["settled"])==1
                    compare_candidate(candidate,w["settled"][0],w["search_log"])
                    pair.append(dict(status=w["status"],tape=w["settled"][0],reveals=w["chance_events"],
                        queries=[{k:q[k] for k in ("step","actor","options","chosen","scores","ending_recovery") if k in q}
                                 for q in w["search_log"]],
                        policies=[dict(step=q["step"],quote=q["quote"],applied=q["applied"],
                                       keys=[s["key"] for s in q["samples"]]) for q in r["b_receipts"]]))
                assert pair[0]==pair[1],(root["id"],policy)
                obs[policy]=digest(pair[0])
            reports.append(dict(**design,identity=obs,room=root["room"],same=True))
    finally:
        RUNNER.close()
    save(BOOT/"hidden-check.json",dict(results=reports,verified=len(reports),lock=sha(BOOT/"hidden-lock.json")))


def inspect(seed):
    runtime=RouteSession(RAW_BOOT)
    try:
        world,row=runtime.world(seed,"GB2")
    finally:
        runtime.close()
    assert row["verified"]
    restore_natural_boundaries(world)
    out=[]
    for f in world["settled"]:
        if f["room"] not in HARD:
            continue
        states=dict(f["cs"])
        for q in world["search_log"]:
            if not f["entry_step"]<=q["step"]<f["entry_step"]+len(f["actions"]):
                continue
            cs=candidate_group(q,world["tape"],False)
            step=None if cs is None else q["step"]+len(cs[0]["path"])-1
            keys=[] if step not in states else [k for k in states[step] if states[step][k]!=cs[0]["endpoint"].get(k)]
            out.append(dict(room=f["room"],query=q["step"],reference=q["has_reference"], candidates=len(cs or []),
                count=q["count"],step=step, found=step in states,differences=keys,
                extra=[] if step not in states else sorted(cs[0]["endpoint"].keys()-states[step].keys())))
    save(BOOT/"source-inspect-restored.json",dict(seed=seed,records=out))
    print(Counter((x["room"],x["reference"],bool(x["candidates"]),x["found"],tuple(x["differences"]),tuple(x["extra"])) for x in out),flush=True)


if __name__ == "__main__":
    cli=ArgumentParser()
    cli.add_argument("phase",choices=("sources","base","extend","production","production-smoke","matched-cost","hidden","inspect"))
    cli.add_argument("--lanes",type=int,default=4)
    cli.add_argument("--pilot-only",action="store_true")
    cli.add_argument("--seed",type=int,default=4022020058)
    args=cli.parse_args()
    if args.phase=="sources":
        freeze_sources(args.lanes)
    elif args.phase=="production":
        run_production(args.lanes)
    elif args.phase=="production-smoke":
        production_smoke()
    elif args.phase=="matched-cost":
        matched_cost(args.lanes)
    elif args.phase=="hidden":
        hidden_check()
    elif args.phase=="inspect":
        inspect(args.seed)
    else:
        run_diagnosis(args.phase,args.lanes,args.pilot_only)
