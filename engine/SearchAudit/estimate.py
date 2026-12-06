"""Prospectively chosen roots, matched conditional worlds and independent native tape proof."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, ThreadPoolExecutor, as_completed, wait
from multiprocessing.util import Finalize
from statistics import median
from time import perf_counter, time
import traceback

from candidates import BUDGETS, CAPS, choose
from search_census import rank
from runtime_audit import Runtimes, digest, parity
from search_study import OUT, RAW, cutoff, open_pin, pin, read, save
from guard import cpu

N = 8


def sample(root, split, i):
    return int.from_bytes(rank("conditional_label",root["id"],split,i)[:8],"little") & ((1<<63)-1)


def menus(runtime, root):
    job = root["job"]
    q = dict(job, one_step=True, audit_root_public=True)
    tick = perf_counter()
    orig, _, old_clock = runtime.run(q,engine="reference")
    m_old, = orig["search_log"]
    timings = {"reference":old_clock}
    out = []
    public = None
    for d in BUDGETS:
        request = dict(q, transition_limit=d)
        request.update(dict(audit_capture=True) if d == 96 else dict(audit_snapshot=0))
        w,_,clock = runtime.run(request,deck=job.get("audit_deck"))
        m, = w["search_log"]
        if d == 96:
            parity(m,m_old)
            assert w["hash"] == orig["hash"]
            assert digest(m["options"]) == root["census"]["menu_digest"]
            assert digest(m.get("scores")) == root["census"]["score_digest"]
            assert (m["actor"] == root["tape"][0]) if "chosen" not in m else (
                m["options"][m["chosen"]]["actions"] == root["tape"][:len(m["options"][m["chosen"]]["actions"])])
            public = w["audit_root_public"]
        else:
            assert public == w["audit_root_public"]
        assert m["stats"]["steps"] <= d
        timings[str(d)] = dict(clock, native_ns=m["generation_ns"], restore_us=w["restore_us"])
        out.append(m)
    return public,out,timings,perf_counter()-tick


def compare_candidate(row, source, logs):
    path = row["path"]
    hit = [a[1] for a in source["actions"]]
    assert hit[:len(path)] == path, "physical candidate binding"
    if row.get("must_deploy"):
        expected_path = row["must_deploy"]
        assert logs[0]["step"] == 0 and "chosen" in logs[0]
        assert logs[0]["options"][logs[0]["chosen"]]["actions"] == expected_path
        path = expected_path
        assert hit[:len(path)] == path
    if row.get("must_act") is not None:
        if hit[0] != row["must_act"] or (len(hit)>1 and (not logs or logs[0]["step"] != 1)):
            raise ValueError("frozen root fallback changed")
    endpoint = row.get("endpoint") or row.get("public_endpoint")
    if endpoint:
        if endpoint.get("terminal"):
            assert len(hit) == len(path) and source["hp"] == endpoint["hp"], "deterministic terminal mismatch"
        else:
            reached = [c for step,c in source["cs"] if step < len(path)]
            assert reached == [endpoint], "deterministic first C mismatch"
            assert source["cs"][0][0] == len(path)-1
    if row["family"] in {"R","DR","EndTurn"} and len(hit)>len(path):
        assert logs and logs[0]["step"] == len(path), "reveal not followed by a fresh O96 search"


def get(runtime, root, row, seed, public, *, perturb=None, witness=False):
    q = dict(root["job"], audit_snapshot=0, audit_root_public=True, paired_sample=seed,
             audit_force=row["path"], audit_log=False)
    if perturb is not None:
        q["paired_scramble_first"] = perturb
    if witness:
        q["witness"] = True
    w,_,timing = runtime.run(q)
    item = dict(candidate=row["id"],sample=seed,status=w["status"], timing=timing, restore_us=w["restore_us"])
    assert w["audit_root_public"] == public, "public root changed"
    if len(w["settled"]) != 1 or w["status"] not in {"BattleVictory","Death","Boss1Clear"}:
        item.update(verified=False, executed=w["steps"], failure=w["status"])
        return item,None
    f, = w["settled"]
    try:
        compare_candidate(row,f,w["search_log"])
    except (AssertionError,ValueError) as exc:
        item.update(verified=False,failure=str(exc) or "candidate contract",
                    executed=w["steps"],rejected_fight=f)
        return item,None
    path = [a[1] for a in f["actions"]]
    check = dict(root["job"], open=True, search=False, force=[], paired_sample=seed, paired_audit=path)
    item.update(fight=f, first_research_step=w["search_log"][0]["step"] if w["search_log"] else None,
                first_research_menu=digest(w["search_log"][0]["options"]) if w["search_log"] else None)
    if witness:
        after=len(row["path"])
        item["observe"] = w["rows"][max(0,after-1):after+1]
    return item,check


def verify(runtime, items, checks):
    if not checks:
        return 0.
    start = perf_counter()
    proofs = runtime.verify_conditional(checks)
    elapsed = perf_counter()-start
    for r, a in zip((x for x in items if "fight" in x),proofs,strict=True):
        f = r["fight"]
        r["verified"] = (a["status"] == "verified" and
                         all(a[k] == f[k] for k in ("hp","win","entry","potions","after","cs")) and
                         a["actions"] == [v[2] for v in f["actions"]])
        r["proof"] = dict(status=a["status"], sha256=digest(a))
        if not r["verified"]:
            r.update(failure="independent native replay mismatch", proof_detail=a)
    return elapsed


def one(runtime, root, pilot, path, draws=N):
    start=perf_counter()
    # Read-only metadata from the original compact public root supplies singleton score inputs.
    job=root["job"]
    w,_,cold=runtime.run(dict(job,search=False,one_step=True,audit_root_public=True))
    frozen_root=w["audit_root_public"]
    job = dict(job,audit_deck=frozen_root["deck"])
    material=dict(root,job=job)
    public, all_menus, timing, gen = menus(runtime,material)
    assert public == frozen_root
    retained, counts = choose(root,all_menus)
    # Candidate identities and selection constraints reach disk before the first label.
    selection = path.with_name(path.name.replace(".json.gz",".candidates.json.gz"))
    select = dict(id=root["id"], public=public, candidates=retained, counts=counts, menus=all_menus,
                  timing=timing, generation_s=gen, restore=cold)
    if selection.exists():
        old=read(selection)
        assert {k:old[k] for k in ("id","public","candidates","counts")} == {
            k:select[k] for k in ("id","public","candidates","counts")},root["id"]
    else:
        save(selection,select)
    rows, proof_s = {}, {}
    source, check = get(runtime,root,retained[0],None,public)
    assert check is not None and [a[1] for a in source["fight"]["actions"]] == root["tape"], "original physical baseline"
    verify_original=dict(root["job"],open=True,search=False,force=root["tape"])
    orig=runtime.verify_original(verify_original)
    f, = orig["settled"]
    assert f == source["fight"], "independent original world replay"
    source["proof"] = dict(status="verified",sha256=digest(f))
    fairness = {}
    if pilot:
        probe = next((a for a in retained if a["family"] in {"DR","R","EndTurn"}),retained[0])
        seed = sample(root,"invariance",0)
        one_,proof = get(runtime,root,probe,seed,public,witness=True)
        two,_ = get(runtime,root,probe,seed,public,perturb=sample(root,"perturb",0),witness=True)
        fields=("status","fight","first_research_step","first_research_menu","observe")
        assert {k:one_.get(k) for k in fields} == {k:two.get(k) for k in fields}, "incoming hidden state changed identical conditional sample"
        if proof:
            verify(runtime,[one_],[proof])
            assert one_["verified"], "fairness probe independent native proof"
        fairness = dict(original=True, shadow=True, route=probe["id"], sample=seed,
                        perturb=sample(root,"perturb",0), witness=one_)
    used=set()
    for panel in ("select","holdout"):
        chunk=path.with_name(path.name.replace(".json.gz",f".{panel}.json.gz"))
        if chunk.exists():
            cached=read(chunk)
            assert cached["root"] == root["id"] and cached["draws"] == draws
            assert cached["candidates"] == pin(selection)["sha256"]
            rows[panel],proof_s[panel]=cached["rows"],cached["proof_s"]
            continue
        collected, checks = [], []
        for i in range(draws):
            key=sample(root,panel,i)
            assert key not in used
            used.add(key)
            for row in retained:
                result, proof = get(runtime,root,row,key,public)
                collected.append(dict(result,i=i))
                if proof:
                    checks.append(proof)
        proof_s[panel]=verify(runtime,collected,checks)
        rows[panel]=collected
        save(chunk,dict(root=root["id"], draws=draws, candidates=pin(selection)["sha256"],rows=collected,proof_s=proof_s[panel]))
    return dict(id=root["id"],metadata={k:root[k] for k in ("panel","stratum","source_panel","entry_size")},
                seed=job["seed"],room=job["room"],enc=job["enc"], turn=all_menus[0]["turn"],
                baseline_fallback="chosen" not in all_menus[0], has_reference=all_menus[0]["has_reference"],
                native_reproduction=True, census=root["census"], counts=counts,
                assets=dict(candidates=pin(selection)), original=source, fairness=fairness,
                results=rows, generation_s=gen, verify_s=proof_s, wall_s=perf_counter()-start)


def contract():
    return dict(draws=dict(primary=N,holdout=N), seed="BLAKE2b with public physical root ID and disjoint namespace per sample phase",
                budgets=BUDGETS, caps=CAPS, reference="Every native D96 candidate on a B root, including singleton. F explicitly forces the visible actor action, then starts fresh O96. Identical physical tapes alias one run.", nested="union of distinct deterministic physical tapes, each component with native exact dedup",
                candidate_rule="highest J-B, near J-B, public mechanism/zone diversity plus deterministic hash; immediate and late reveals stratified by barrier category",
                strategy="apply force prefix if any, then freeze U5313/J-B-2048/O96; native gain is settled HP including victory healing",
                analysis="choose once by primary paired mean HP; deterministic order tie favors incumbent; estimate paired gain on all eight fresh worlds; no route with missing proof can enter a comparison requiring its label",
                multiplicity="opportunity frequencies are descriptive one-sided paired 95% lower bound above zero and holdout gain at least 1 HP",
                phases=("representative","targeted","reference"), confirm="Existing 12I development only")


_WORKER = None


def initialize_process():
    global _WORKER
    _WORKER=Runtimes()
    Finalize(None,_WORKER.close,exitpriority=20)


def short_result(record, draws):
    if "results" not in record:
        return record
    iterations=record["results"]
    return dict(id=record["id"], candidate_instances=len(iterations["select"])//draws,
                routes=sum(map(len,iterations.values())), verified=sum(bool(x["verified"]) for seq in iterations.values() for x in seq),
                wall_s=record["wall_s"])


def root_task(runtime, r, stage, path, draws):
    if path.exists():
        return short_result(read(path), draws),pin(path)
    try:
        if stage=="full_d96":
            from full_d96 import finish_root
            record=finish_root(runtime,r,path,draws)
        else:
            record=one(runtime,r,stage in ("smoke","pilot"),path,draws)
    except Exception:
        record=dict(id=r["id"],failure=traceback.format_exc(),panel=r["panel"], stratum=r["stratum"], seed=r["job"]["seed"])
        runtime.reset()
    save(path,record)
    return short_result(record, draws),pin(path)


def process_task(r, stage, path, draws):
    return root_task(_WORKER,r,stage,path,draws)


def run(stage, lanes, process_count=0, limit=None):
    draws = N
    if stage == "smoke":
        from search_census import root
        smoke = read(OUT/"census-smoke.json")
        queue = [root(f, max(f["rows"],key=lambda r:(r["immediate_active"], r["later_barrier"], r["count"])),
                      "smoke", "mixed") for each in smoke["files"] for f in read(open_pin(each))]
        draws = 1
    elif stage=="full_d96":
        from full_d96 import source_case
        queue=[r for r in read(OUT/"full-d96-contract.json")["roots"] if source_case(r).is_file()]
    else:
        plan=read(OUT/"reference-design.json")
        queue=plan["pilot"] if stage in ("pilot","speed") else plan["remainder"]+plan["reference_remainder"]
        if stage=="speed":
            queue=queue[:4]+queue[-4:]
    if stage == "formal":
        freeze=read(OUT/"formal-contract.json")
        if (OUT/"parallel-allocation.json").exists():
            freeze=read(OUT/"parallel-allocation.json")
        assert digest(freeze["candidate_contract"]) == digest(contract())
        by_id={x["id"]:x for x in queue}
        queue=[by_id[k] for k in freeze["ids"]]
    if limit is not None: queue=queue[:limit]
    runtime=Runtimes() if not process_count else None
    edge=perf_counter()
    consumed=cpu()
    refs=[]
    directory=RAW/"estimates"/stage
    def target(r):
        return directory/(r["id"].replace(":","-")+".json.gz")
    def work(r):
        return root_task(runtime,r,stage,target(r),draws)
    rows=[]
    def heartbeat():
        complete=[r for r in rows if "wall_s" in r]
        candidates=sum(r["candidate_instances"] for r in complete)
        routes=sum(r["routes"] for r in complete)
        verified=sum(r["verified"] for r in complete)
        return dict(stage=stage,planned=len(queue),returned=len(rows),complete=len(complete),
                    candidate_instances=candidates,routes=routes,verified=verified,failed=len(rows)-len(complete),
                    wall=perf_counter()-edge,cpu=cpu()-consumed,files=sorted(refs,key=lambda x:x["path"]))
    def keep(future):
        row, ref=future.result()
        rows.append(row)
        refs.append(ref)
        if "failure" in row:
            print(row["id"],row["failure"],flush=True)
        save(OUT/f"{stage}.json",heartbeat())
        if len(rows)%max(process_count or lanes,1)==0 or len(rows)==len(queue):
            h=heartbeat()
            print(stage,*(f"{k}={h[k]}" for k in ("returned","complete","routes","verified","wall")),flush=True)

    if process_count:
        with ProcessPoolExecutor(process_count,initializer=initialize_process) as pool:
            pending=set()
            remaining=iter(queue)
            def submit():
                r=next(remaining,None)
                if r is not None:
                    pending.add(pool.submit(process_task,r,stage,target(r),draws))
            for _ in range(process_count):
                if time()+45 < cutoff(): submit()
            while pending:
                done,pending=wait(pending,timeout=15,return_when=FIRST_COMPLETED)
                for task in done:
                    keep(task)
                    measured=[x["wall_s"] for x in rows if "wall_s" in x]
                    margin=max(45,1.7*median(measured)) if measured else 95
                    if time()+margin < cutoff():
                        submit()
    else:
        try:
            with ThreadPoolExecutor(lanes) as pool:
                for i in range(0,len(queue),lanes):
                    measured=[r["wall_s"] for r in rows if "wall_s" in r]
                    if time()+max(32,2*median(measured) if measured else 130)>=cutoff():
                        break
                    for task in as_completed([pool.submit(work,r) for r in queue[i:i+lanes]]):
                        keep(task)
        finally:
            runtime.close()
    save(OUT/f"{stage}.json",heartbeat())
    if stage == "pilot":
        h=heartbeat()
        if h["complete"] < 24 or h["verified"]/max(h["routes"],1) < .97:
            raise ValueError("pilot gate: require 24 roots and 97% verified condition routes")
        remain=plan["remainder"]
        reference=plan["reference_remainder"]
        # Reserve time for the isolated B panel before general roots.
        routes_per_second=h["routes"]/max(h["wall"],1)
        volume=max(0,int((cutoff()-time()-80)*routes_per_second*.77))
        estimate_B=lambda r:16*(r["census"]["count"]+10)
        estimate_general=lambda r:16*(r["census"]["count"]+10) if (
            not r["census"]["has_reference"] and r["census"]["count"]) else 16*15
        chosen=[]; cost=0
        for j in range(0,len(reference),2):
            pair=reference[j:j+2]
            if cost+sum(estimate_B(x) for x in pair)>volume:
                break
            chosen.extend(pair)
            cost+=sum(estimate_B(x) for x in pair)
        available=[]
        for j in range(0,len(remain),2):
            pair=remain[j:j+2]
            if cost+sum(estimate_general(x) for x in pair)>volume:
                break
            available.extend(pair)
            cost+=sum(estimate_general(x) for x in pair)
        prioritized=chosen
        chosen=[]
        while prioritized or available:
            chosen.extend(prioritized[:8]+available[:4])
            prioritized=prioritized[8:]
            available=available[4:]
        save(OUT/"formal-contract.json",dict(candidate_contract=contract(), ids=[x["id"] for x in chosen],
                                            estimated_route_capacity=volume, estimated_allocation_routes=cost, pilot=h, freeze_epoch=time()))
        print("formal frozen",len(chosen),"roots",flush=True)


if __name__=="__main__":
    parser = ArgumentParser()
    parser.add_argument("stage",choices=("smoke","pilot","speed","formal","full_d96"))
    parser.add_argument("--lanes", type=int,default=12)
    parser.add_argument("--processes", type=int,default=0)
    parser.add_argument("--limit", type=int)
    args=parser.parse_args()
    assert args.limit is None or args.stage=="full_d96"
    run(args.stage,args.lanes,args.processes,args.limit)
