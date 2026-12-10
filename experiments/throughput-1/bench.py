"""Run paired native collection and independent FULL verification on frozen panels."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import gzip
from hashlib import sha256
import os
import random
import shutil
from time import perf_counter_ns as clock
from uuid import uuid4

from tp1_entry import FLOOR, HERE, POLICY, PREVIOUS, RANK1, ROOT, open_pin, output, pin, read, save, sha

from replay import Standard, ARM, rank_native, p
from client import Client
from act2_play import without_times
import chance_runtime
import runtime20


CORE = ("actions", "queries", "conditional_B", "conditional_C", "fight", "after", "actual_proof")
MODES = {
    "A": ("worker", False, False, 0, False),
    "B": ("worker", True, False, 0, False),
    "F": ("worker", False, False, 0, True),
    "M": ("tp1-file", False, False, 0, True),
    "D": ("tp1-file", True, False, 0, True),
    "P": ("tp1-pipe", True, False, 0, True),
    "C": ("tp1-pipe", True, True, 0, True),
    "L": ("tp1-pipe", True, True, 1, True),
    "S": ("tp1-pipe", True, True, 8, True),
    "T": ("tp1-pipe", True, True, 32, True),
    "O": ("tp1-pipe", True, True, 8, True),
    "U": ("tp1-pipe", True, True, 8, True),
}
SYNC = None
CURSOR = None


def meters_of(baseline):
    return {row["id"]: row["digest"] for row in baseline["rows"] if row["rep"] == 1}


def freeze_holdout():
    prior = PREVIOUS / "panel/panel.json"
    old = read(prior)
    seen = {c["menu"]["seed"] for c in old["cases"]}
    ledger = RANK1 / "production-v1/result.json"
    accepted = [x for x in read(ledger)["accepted"] if x["role"] == "dev" and x["valid"]]
    groups = defaultdict(list)
    unique = set()
    for ref in accepted:
        row = read(open_pin(ref["menu"]))
        menu = row["menu"]
        if menu["seed"] in seen or menu["seed"] in unique:
            continue
        unique.add(menu["seed"])
        i = int.from_bytes(sha256(f'tp1-holdout/{menu["seed"]}'.encode()).digest()[:4], "little")
        for tier in ("N", "E", "Boss"):
            scenarios = [s for s in row["scenarios"] if s["scenario"]["tier"] == tier]
            assert len(scenarios) >= 2, (ref["index"], tier)
            option = (i // len(scenarios)) % 4
            candidates = []
            for offset in range(min(6, len(scenarios))):
                chosen = scenarios[(i + offset) % len(scenarios)]
                candidates.append(dict(act=menu["act"], tier=tier, option=option, menu=menu,
                                       source=row["root"]["alternatives"][option], scenario=chosen["scenario"],
                                       expected=chosen["options"][option], original_menu=ref["menu"],
                                       original_proof=ref["proof"]))
            groups[menu["act"], tier].append(candidates)
    cases = []
    for _, candidates in sorted(groups.items()):
        candidates.sort(key=lambda pair: (len(pair[0]["source"]["deck"]), pair[0]["menu"]["seed"]))
        if len(candidates) >= 24:
            selected = [candidates[i*len(candidates)//24][0] for i in range(24)]
        else:
            selected = [candidates[i % len(candidates)][i // len(candidates)] for i in range(24)]
        cases.extend(selected)
    assert len(cases) == 144
    random.Random(821634).shuffle(cases)
    for i, c in enumerate(cases):
        c["id"] = i
    save(output() / "panel.json", dict(cases=cases, binary=old["binary"], proof=old["proof"],
                                      policy=sha(POLICY), source=pin(ledger), excludes=pin(prior)))


def query_for(case):
    scenario = case["scenario"]
    return dict(act2_standard=case["act"] == 2, prefix=case["menu"]["tape"]+[case["option"]],
                enc=scenario["encounter"], hp=scenario["mode"], key=scenario["key"], rep22_progress=True)


def proof_jobs(seed, query, world, data):
    base = p.full(seed, task="C", open=True, outer_query=query)
    actual = dict(base, paired_audit=world["tape"])
    short = []
    for group in (data["b_receipts"], data["c_receipts"]):
        for quote in group:
            job = dict(base, outer_battle_prefix=world["tape"][:quote["step"]])
            short.extend(runtime20.proof_job({"job": job}, row) for row in quote["samples"])
    return actual, [job for job in short if job is not None]


def combined(lab, client, seed, query, world, data, counts):
    start = clock()
    actual, short = proof_jobs(seed, query, world, data)
    counts["bundle_jobs_ns"] += clock() - start
    check = client.check
    deferred = None

    def single(jobs):
        nonlocal deferred
        if deferred is None:
            assert jobs == [actual]
            main, *deferred = check(jobs + short)
            return [main]
        assert jobs == short and len(deferred) == len(short)
        return deferred

    client.check = single
    try:
        return lab.prove_battle(seed, query, ARM, world, data)
    finally:
        client.check = check


def digest(proof):
    data = without_times({k: proof[k] for k in CORE})
    return sha256(p.orjson.dumps(data, option=p.orjson.OPT_SORT_KEYS)).hexdigest()


def validated(case, proof):
    assert proof["verified"] is True and not proof["invalid"], case["id"]
    rank_native.equal(case["source"], proof["entry"]["source"], rank_native.INVENTORY)
    actual = (proof["status"], int(proof["hp"] if proof["win"] else 0), len(proof["actions"]), proof["short_verified"])
    expect = case["expected"]
    assert actual == tuple(expect[k] for k in ("terminal", "Y", "actions", "short_verified")), (case["id"], actual)
    return digest(proof)


def publish(path, body, fingerprint):
    """Publication requires validated, complete evidence. Pending files are invisible to readers."""
    if path.exists():
        item = read(path)
        if item["digest"] != fingerprint or digest(item["proof"]) != fingerprint:
            raise ValueError("conflicting evidence at an existing case identity")
        return pin(path), False
    temporary = path.with_suffix(path.suffix + f".{uuid4().hex}.writing")
    with temporary.open("xb") as stream:
        stream.write(body)
    # The scheduler owns each case identity in exactly one lane.
    temporary.rename(path)
    return pin(path), True


def init(sync, cursor):
    global SYNC, CURSOR
    SYNC, CURSOR = sync, cursor


def assign(cohorts):
    if CURSOR is None:
        yield from cohorts
        return
    while shutil.disk_usage(ROOT).free >= FLOOR:
        with CURSOR.get_lock():
            index = CURSOR.value
            if index == len(cohorts):
                break
            CURSOR.value += 1
        yield from cohorts[index]


def run_lane(task):
    from guard import cpu as job_cpu
    number, cases, prime, plan, sequence, baseline, binary, collector, warm, fresh_check, separate = task
    home = output() / "tmp" / str(os.getpid())
    home.mkdir()
    lab = Standard(home, open_pin(collector or plan["binary"]), open_pin(plan["proof"]))
    idle = lab.check
    idle.close()
    clients = {}
    counts = Counter()
    source_job, source_hash, verify = runtime20.proof_job, chance_runtime.digest, lab.audit.verify

    def built(*args, **kwargs):
        start = clock()
        answer = source_job(*args, **kwargs)
        counts["construct_short_job_ns"] += clock() - start
        return answer

    def hashed(*args, **kwargs):
        start = clock()
        answer = source_hash(*args, **kwargs)
        counts["short_evidence_digest_ns"] += clock() - start
        return answer

    def verified(*args, **kwargs):
        start = clock()
        answer = verify(*args, **kwargs)
        counts["short_host_verify_inclusive_ns"] += clock() - start
        return answer

    runtime20.proof_job, chance_runtime.digest, lab.audit.verify = built, hashed, verified
    run_native = lab.lab.run
    current_mode = None

    def native(job, *args, **kwargs):
        if current_mode in ("O", "U"):
            job = job | {"perf21_search": True, "perf21_duplicates": current_mode == "U"}
        return run_native(job, *args, **kwargs)

    lab.lab.run = native

    def collect_case(case, mode):
        nonlocal current_mode
        current_mode = mode
        query = query_for(case)
        seed = case["menu"]["seed"]
        start = clock()
        world, data = lab.collect_battle(seed, query, ARM)
        return seed, query, world, data, clock() - start

    def run(case, mode, phase=None, collected=None):
        wire, bundle, compact, window, profile = MODES[mode]
        key = wire, profile
        if key not in clients:
            source = plan["proof"] if wire == "worker" else binary
            clients[key] = Client(open_pin(source), wire)
        client = clients[key]
        client.compact, client.window, client.profile = compact, window if phase is not None else 0, profile
        client.receipts.clear()
        lab.check = client
        seed, query, world, data, native = collect_case(case, mode) if collected is None else collected
        counts.clear()
        start = clock()
        if bundle:
            proof = combined(lab, client, seed, query, world, data, counts)
        else:
            proof = lab.prove_battle(seed, query, ARM, world, data)
        proof_ns = clock() - start
        stamps = list(client.receipts)
        count = sum(q["host"]["jobs"] for q in stamps)
        assert count == 1 + proof["short_verified"], (case["id"], count, proof["short_verified"])
        start = clock()
        token = validated(case, proof)
        if baseline and token != baseline[case["id"]]:
            save(output() / f"diff-{phase}-{case['id']}.json.gz", dict(proof=proof, digest=token,
                 expected=baseline[case["id"]], meters=stamps))
            raise RuntimeError(f"historical semantic difference on case {case['id']}")
        hash_ns = clock() - start
        if phase is None:
            return None
        start = clock()
        raw = p.orjson.dumps(dict(proof=proof, meters=stamps, digest=token))
        serialize_ns = clock() - start
        start = clock()
        body = gzip.compress(raw, compresslevel=1, mtime=0)
        compress_ns = clock() - start
        start = clock()
        file, new = publish(output() / f"p{phase:02}-{case['id']:03}.json.gz", body, token)
        write_ns = clock() - start
        assert new
        return dict(id=case["id"], act=case["act"], tier=case["tier"], mode=mode, phase=phase,
                    native_ns=native, proof_ns=proof_ns, validate_digest_ns=hash_ns,
                    evidence_serialize_ns=serialize_ns, evidence_compress_ns=compress_ns,
                    evidence_write_index_ns=write_ns, evidence_raw=len(raw), evidence_gzip=len(body),
                    short=proof["short_verified"], file=file, digest=token, meters=stamps,
                    host_proof=dict(counts), o96_queries=len(world["search_log"]),
                    o96_ns=sum(q["generation_ns"] for q in world["search_log"]),
                    o96_native=world.get("perf21_search"), collector_profile=world.get("profile1"))

    ledger = output() / f"lane-{number:02}.jsonl"
    rows = []
    phases = []
    try:
        if warm and not fresh_check:
            initialized = set()
            for mode in sequence:
                key = MODES[mode][0], MODES[mode][4]
                if key not in initialized and shutil.disk_usage(ROOT).free >= FLOOR:
                    run(prime, mode)
                    initialized.add(key)
        for phase, mode in enumerate(sequence):
            if warm and fresh_check and shutil.disk_usage(ROOT).free >= FLOOR:
                run(prime, mode)
            SYNC.wait(timeout=180)
            if CURSOR is not None:
                if number == 0:
                    CURSOR.value = 0
                SYNC.wait(timeout=180)
            cpu_start = job_cpu()
            start = clock()
            count = 0
            if separate:
                pending = []
                for case in assign(cases):
                    if shutil.disk_usage(ROOT).free < FLOOR:
                        break
                    pending.append((case, collect_case(case, mode)))
                native_end = clock()
                SYNC.wait(timeout=180)
                proof_start = clock()
            else:
                pending = ((case, None) for case in assign(cases))
                native_end = proof_start = None
            for case, collected in pending:
                if shutil.disk_usage(ROOT).free < FLOOR:
                    break
                row = run(case, mode, phase, collected)
                rows.append(row)
                count += 1
                with ledger.open("ab") as stream:
                    stream.write(p.orjson.dumps(dict(phase=phase, id=row["id"], digest=row["digest"],
                                                     file=row["file"])) + b"\n")
            end = clock()
            key = MODES[mode][0], MODES[mode][4]
            phases.append(dict(start=start, stop=end, complete=count, cpu_start=cpu_start, cpu_end=job_cpu(),
                               native_end=native_end, proof_start=proof_start,
                               verifier_memory=clients[key].memory() if key in clients else None))
            if separate:
                pending.clear()
            print(f"lane={number} phase={phase} mode={mode} count={count} wall={(end-start)/1e9:.3f}", flush=True)
            SYNC.wait(timeout=180)
            if fresh_check and key in clients:
                clients.pop(key).close()
        return dict(rows=rows, phases=phases)
    except BaseException:
        SYNC.abort()
        notes = []
        for client in clients.values():
            client.err.flush()
            notes.append(dict(mode=client.mode, stderr=(client.work/"stderr").read_text(errors="replace")[-16000:]))
        save(output() / f"lane-{number:02}-failure.json", notes)
        raise
    finally:
        for client in clients.values():
            client.close()
        lab.check = idle
        lab.close()


def ancestry_groups(cases):
    cohorts = defaultdict(list)
    for item in cases:
        cohorts[(item["menu"]["seed"], tuple(item["menu"]["tape"]))].append(item)
    return list(cohorts.values())


def groups(cases, lanes, arrangement):
    if arrangement == "random":
        return [cases[i::lanes] for i in range(lanes)]
    blocks = [[] for _ in range(lanes)]
    for block in sorted(ancestry_groups(cases), key=lambda b: -len(b)):
        target = min(blocks, key=len)
        target.extend(block)
    if arrangement == "interleave":
        for lane in blocks:
            lane.sort(key=lambda item: item["id"])
    return blocks


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("panel", choices=("freeze-holdout", "fixed", "holdout"))
    cli.add_argument("--workers", type=int, default=6)
    cli.add_argument("--arms", default="ABCSSTTCBA")
    cli.add_argument("--limit", type=int, default=144)
    cli.add_argument("--arrangement", choices=("random", "cohort", "interleave", "dynamic"), default="cohort")
    cli.add_argument("--balanced", action="store_true", help="Take an equal bounded sample from the six strata")
    cli.add_argument("--cold", action="store_true")
    cli.add_argument("--fresh-check", action="store_true", help="Reset proof processes between passes without timing startup")
    cli.add_argument("--verifier", choices=("verifier", "verifier-bound"), default="verifier")
    cli.add_argument("--separate-stages", action="store_true")
    args = cli.parse_args()
    if args.panel == "freeze-holdout":
        freeze_holdout()
        return
    assert 1 <= args.workers <= 6 and 1 <= args.limit <= 144 and set(args.arms) <= MODES.keys()
    panel = PREVIOUS / "panel/panel.json" if args.panel == "fixed" else ROOT / "holdout-panel/panel.json"
    plan = read(panel)
    assert sha(POLICY) == plan["policy"]
    cases = plan["cases"][:args.limit]
    if args.balanced:
        assert args.limit % 6 == 0
        cases = [item for act in (1, 2) for tier in ("N", "E", "Boss")
                 for item in [c for c in plan["cases"] if (c["act"], c["tier"]) == (act, tier)][:args.limit//6]]
    dynamic = args.arrangement == "dynamic"
    assert not (dynamic and args.separate_stages)
    if dynamic:
        # Order cohorts using only public tier and deck size, keeping each ancestor together.
        cohort_order = sorted(ancestry_groups(cases), reverse=True,
                              key=lambda block: sum(len(x["source"]["deck"]) + 10*(x["tier"] == "N") for x in block))
        paths = [cohort_order] * args.workers
    else:
        paths = groups(cases, args.workers, args.arrangement)
    assert all(paths)
    baseline = meters_of(read(PREVIOUS / "prod6b/result.json")) if args.panel == "fixed" else {}
    needs_candidate = any(MODES[mode][0] != "worker" for mode in args.arms)
    binary = read(ROOT / args.verifier / "artifact.json")["binary"] if needs_candidate else None
    collector = read(ROOT / "o96-build-v3/artifact.json")["binary"] if set(args.arms) & {"O", "U"} else None
    from multiprocessing import get_context
    ctx = get_context("spawn")
    tasks = [(i, c, cases[-1-i] if dynamic else c[-1], plan, args.arms, baseline, binary, collector,
              not args.cold, args.fresh_check, args.separate_stages) for i, c in enumerate(paths)]
    start = clock()
    with ProcessPoolExecutor(max_workers=len(tasks), mp_context=ctx, initializer=init,
                             initargs=(ctx.Barrier(len(tasks)), ctx.Value("i",0) if dynamic else None)) as workers:
        results = list(workers.map(run_lane, tasks))
    rows = [row for lane in results for row in lane["rows"]]
    phases = []
    for i, mode in enumerate(args.arms):
        by_lane = [lane["phases"][i] for lane in results]
        ids = [row["id"] for row in rows if row["phase"] == i]
        assert len(ids) == len(set(ids))
        lo, hi = min(x["start"] for x in by_lane), max(x["stop"] for x in by_lane)
        phases.append(dict(mode=mode, wall_ns=hi-lo, latest_lane_tail_ns=hi-min(x["stop"] for x in by_lane),
                           cpu_s=max(x["cpu_end"] for x in by_lane)-min(x["cpu_start"] for x in by_lane),
                           verifier_memory=[x["verifier_memory"] for x in by_lane],
                           completed=sum(x["complete"] for x in by_lane), start=lo, stop=hi))
        if args.separate_stages:
            phases[-1].update(native_segment_ns=max(x["native_end"] for x in by_lane)-lo,
                              proof_segment_ns=hi-min(x["proof_start"] for x in by_lane))
    comparison = defaultdict(set)
    for row in rows:
        comparison[row["id"]].add(row["digest"])
    assert all(len(s) == 1 for s in comparison.values()), "paired FULL semantic difference"
    save(output() / "result.json", dict(panel=pin(panel), candidate=binary, collector=collector, baseline=plan["proof"],
         workers=len(tasks), warm=not args.cold, fresh_check=args.fresh_check, arrangement=args.arrangement, wall_ns=clock()-start,
         phases=phases, rows=rows, completed=len(rows), distinct=len(comparison), time=datetime.now().astimezone().isoformat()))
    print(f"verified {len(rows)} FULL ({len(comparison)} cases)", flush=True)


if __name__ == "__main__":
    main()
