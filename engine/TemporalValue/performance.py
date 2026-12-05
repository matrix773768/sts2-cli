"""Fixed dev-panel CPU/menu measurements with the frozen compact O96 host."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter, perf_counter_ns
import os

import numpy as np
import torch

from temp_paths import BASE, HARD, LEARN, OUT, RAW, bind, native_context, read, save, sha
from temporal_features import FPS, SCHEMA
from temporal_scoring import PublicEncoder, TemporalScorer, initialized

STRICT = ("old", "bypass-T1", "T0-init", "T1-init")
PROBES = ("T0-probe", "T1-probe")
MODES = STRICT + PROBES


def identity(entry):
    job = entry["job"]
    return job["seed"], len(job["prefix"])


def dev_panel(per_room):
    raw = HARD / "panel.json"
    entries = read(raw)["panels"]
    panel = []
    for room in ("Elite", "Boss"):
        grouped = defaultdict(list)
        for entry in entries[room]:
            grouped[entry["job"]["enc"]].append(entry)
        chosen = []
        for i in range(max(map(len, grouped.values()))):
            for enc in sorted(grouped):
                if i < len(grouped[enc]):
                    chosen.append(grouped[enc][i])
            if len(chosen)>=per_room:
                break
        panel.extend(chosen[:per_room])
    assert len(panel)==2*per_room and len({identity(e) for e in panel})==len(panel)
    return panel, sha(raw)


def episode(q, worker, lane, scorer, bypass, capture):
    from pipeline import digest

    stats = lane.clock = Counter()
    received = []

    def score(query):
        if capture:
            received.append({k: query[k] for k in ("c_menu", "deck", "score_only")})
        return scorer.score(query, stats, bypass=bypass) if scorer else lane.score(query)

    job = dict(q, open=True, search=True, transition_limit=96)
    world, menus, _ = worker.run(job, score, lane.outer, stats)
    fight, = world["settled"]
    assert fight["enc"]==q["enc"] and fight["room"]==q["room"]
    logs = world["search_log"]
    assert all(m["stats"]["steps"] <= 96 for m in logs)
    stable = [{k:v for k,v in m.items() if k!="generation_ns"} for m in logs]
    r = dict(room=q["room"], seed=q["seed"], entry=len(q["prefix"]), encounter=q["enc"],
             transitions=sum(m["stats"]["steps"] for m in logs), native_menus=len(logs), score_queries=len(menus),
             generation_ns=sum(m["generation_ns"] for m in logs),
             scored_candidates=sum(len(values) for _,_,values in menus), steps=world["steps"],
             physical=digest(fight["actions"]), settled=digest(fight), native_hash=world["hash"],
             menus=digest(stable), scores=digest([(answer, values) for _,answer,values in menus]))
    return job, world, r, received, stats


def pass_panel(panel, workers, mode, capture=False):
    from battle import force_replay
    from guard import cpu
    from pipeline import Lane

    p, first_lane, Worker, proof = native_context()
    rows = [[] for _ in range(workers)]
    for i, item in enumerate(panel):
        rows[i % workers].append(item)

    def setup(lane):
        if mode=="old":
            return lane, None
        model = initialized(mode.split("-")[0] if mode!="bypass-T1" else "T1", lane.sc.model,
                            nonzero_probe=mode in PROBES)
        return lane, TemporalScorer(model)

    tick = perf_counter()
    lanes = [setup(first_lane)] + [setup(Lane("O96","compact")) for _ in range(workers-1)]
    startup = perf_counter()-tick

    def play(w):
        lane, scorer = lanes[w]
        worker = Worker(lane.exe, True)
        results = []
        try:
            for item in rows[w]:
                results.append(episode(item["job"], worker, lane, scorer, mode=="bypass-T1", capture))
            return results
        finally:
            worker.close()

    t0, c0 = perf_counter(), cpu()
    if workers==1:
        batches = [play(0)]
    else:
        with ThreadPoolExecutor(workers) as pool:
            batches = list(pool.map(play, range(workers)))
    battle_wall, battle_cpu = perf_counter()-t0, cpu()-c0
    results = [row for batch in batches for row in batch]
    jobs = [q for q, *_ in results]
    played = [w for _, w, *_ in results]
    a0, a_cpu0 = perf_counter(), cpu()
    # Frozen independent replay of physical actions with neither temporal scorer
    # nor open combat search in the verifier.
    for i in range(0, len(jobs), 12):
        verified = force_replay(p, proof, jobs[i:i+12], played[i:i+12])
        for v, actual in zip(verified, played[i:i+12], strict=True):
            assert actual["settled"] == v["settled"] and actual["hash"]==v["hash"]
    audit_wall, audit_cpu = perf_counter()-a0, cpu()-a_cpu0
    summary = Counter()
    timers = Counter()
    for _, _, row, _, clock in results:
        timers.update(clock)
        for k in ("transitions","native_menus","score_queries","generation_ns","scored_candidates","steps"):
            summary[k] += row[k]
    timing = dict(arm=mode, workers=workers, fights=len(panel), startup_s=startup,
                  battle_wall_s=battle_wall, battle_cpu_s=battle_cpu, audit_wall_s=audit_wall, audit_cpu_s=audit_cpu,
                  battles_per_second=len(panel)/battle_wall, independent_proof=len(panel), timings_ns=timers,
                  totals=summary, rows=[x[2] for x in results])
    menus = [q for _,_,_,qs,_ in results for q in qs]
    return timing, menus


def record_parity(runs):
    base = {}
    diff = Counter()
    fields = ("physical", "settled", "native_hash", "menus", "scores", "transitions")
    for r in runs:
        for item in r["rows"]:
            key = (item["seed"], item["entry"])
            sig = tuple(item[k] for k in fields)
            arm = r["arm"]
            if arm=="old":
                assert base.setdefault(key, sig)==sig
            if arm in STRICT:
                assert base[key]==sig, (arm,key)
                diff[arm+"/strict_identical"] += 1
            else:
                ref = base[key]
                diff[arm+"/compared"] += 1
                diff[arm+"/physical_changed"] += ref[0]!=sig[0]
                diff[arm+"/candidate_log_changed"] += ref[3]!=sig[3]
                diff[arm+"/transition_delta"] += sig[-1]-ref[-1]
    return diff


def distributions(samples):
    a = np.asarray(samples, dtype=np.float64)
    return dict(samples=len(samples), p50_us=float(np.median(a)/1000), p95_us=float(np.quantile(a,.95)/1000))


def timed(fn, repeats):
    for _ in range(3):
        fn()
    samples = []
    for _ in range(repeats):
        start = perf_counter_ns()
        fn()
        samples.append(perf_counter_ns()-start)
    return distributions(samples)


@torch.no_grad()
def micro(menus, proof_per_shape=13):
    # Real candidate menus only. The single case is a nonterminal native C
    # from the same captured input. Smaller batches use a native menu prefix.
    _, lane, _, _ = native_context()
    scorers = {arch:TemporalScorer(initialized(arch, lane.sc.model)) for arch in ("T0","T1")}
    encoder = PublicEncoder()
    real = [(q, sum(not o["end"].get("terminal") for o in q["c_menu"])) for q in menus]
    real = [(q,n) for q,n in real if n>0]
    ordered = sorted(real, key=lambda x:x[1])
    largest = ordered[-1][0]
    live = [o for o in largest["c_menu"] if not o["end"].get("terminal")]
    groups = {"single":dict(c_menu=live[:1],deck=largest["deck"])}
    for size in (4, 8, 16, 32):
        if len(live)>=size:
            groups[f"batch-{size}"] = dict(c_menu=live[:size], deck=largest["deck"])
    for size in (8, 20, 40):
        best = min(ordered, key=lambda x:abs(x[1]-size))[0]
        groups[f"whole-target-{size}"] = best
    results = {}
    for name,q in groups.items():
        boards = [o["end"] for o in q["c_menu"]]
        times = Counter()
        mat = encoder.prepare(boards,q["deck"],times)
        bt = mat.batch
        sizes = {n:getattr(bt,n).nelement()*getattr(bt,n).element_size()
                 for n in ("table","indices","rows","weights","windows","moves","alive")}
        result = dict(candidates=len(boards), nonterminal=len(mat.positions), entity_width=bt.indices.shape[1],
                    active_entities=bt.rows.shape[1], enemy_slots=bt.groups-1, bytes=sizes,
                    cpu_fp32={}, full_score_warm={}, prep_components={})
        lane.clock=Counter()
        result["cpu_fp32"]["old"] = timed(lambda:lane.sc.model(bt.table,bt.indices,bt.groups),proof_per_shape)
        result["full_score_warm"]["old"] = timed(lambda:lane.score(q),proof_per_shape)
        result["full_score_warm"]["bypass-T1"] = timed(lambda:scorers["T1"].score(q,bypass=True),proof_per_shape)
        for k,sc in scorers.items():
            result["cpu_fp32"][k] = timed(lambda:sc.model(bt),proof_per_shape)
            result["full_score_warm"][k] = timed(lambda:sc.score(q),proof_per_shape)
        # This times only T1's four recurrent updates given precomputed r_t.
        model = scorers["T1"].model
        _,pl,p,e = model.old_components(bt)
        group = (e*bt.alive[...,None]).sum(1)
        _, diag = model(bt, diagnostics=True)
        result["recurrence_only"] = timed(lambda:model.recurrent(p,group,diag["battlefield"]),proof_per_shape)
        buf = defaultdict(list)
        for _ in range(proof_per_shape):
            local=Counter()
            encoder.prepare(boards,q["deck"],local)
            for k in ("legacy_encode_ns","public_reconstruct_ns","temporal_pack_ns"):
                buf[k].append(local[k])
        result["prep_components"] = {k:distributions(v) for k,v in buf.items()}
        results[name] = result
    return dict(captured_menus=len(menus), sizes=dict(Counter(len(q["c_menu"]) for q in menus)), rows=results)


def training_cost():
    """Batched forward/backward CPU capacity, no updates or weights."""
    from temporal_coverage import training_examples

    _, lane, _, _ = native_context()
    rooms = {"Elite": [], "Boss": []}
    for row in training_examples(64):
        examples = rooms[row[0]]
        if len(examples)<80:
            examples.append(row)
        if all(len(xs)==80 for xs in rooms.values()):
            break
    assert all(len(xs)==80 for xs in rooms.values())
    samples = rooms["Elite"] + rooms["Boss"]
    encoder = PublicEncoder()
    t = perf_counter()
    batch = encoder.prepare_pairs([s[-3] for s in samples], [s[-2] for s in samples]).batch
    encode_time = perf_counter()-t
    target = torch.tensor([s[-1] for s in samples], dtype=torch.float32)
    answers = {}
    for arch in ("T0","T1"):
        m = initialized(arch,lane.sc.model).train()
        def work():
            m.zero_grad(set_to_none=True)
            (m(batch)-target).square().mean().backward()
        values=timed(work,3)
        values.update(batch=160, rooms={k:len(v) for k,v in rooms.items()}, optimizer_updates=0,
                      encoded_padded_rows=batch.indices.shape[1], initial_batch_encode_s=encode_time)
        answers[arch]=values
    return answers


def main():
    cli = ArgumentParser()
    cli.add_argument("--per-room", type=int, default=24)
    cli.add_argument("--lanes",type=int,nargs="+",default=[1,8])
    cli.add_argument("--quick",action="store_true")
    opt=cli.parse_args()
    if not 6<=opt.per_room<=64 or any(n<1 or n>16 for n in opt.lanes):
        cli.error("bounded dev timing needs 6..64 per room and 1..16 lanes")
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    panel,fingerprint=dev_panel(opt.per_room)
    runs=[]
    menus=None
    original=perf_counter()
    for lanes in opt.lanes:
        # First round fixes strict comparison. A reverse repeat interleaves
        # the order so later CPU warmth does not always benefit one network.
        for repeat in range(1 if opt.quick else 2):
            ordered=MODES if repeat==0 else tuple(reversed(MODES))
            current_panel=panel if repeat==0 else list(reversed(panel))
            for arm in ordered:
                run,capture=pass_panel(current_panel,lanes,arm,menus is None and arm=="old")
                run["rep"]=repeat
                runs.append(run)
                if capture:
                    menus=capture
                print(lanes,repeat,arm,"fights",run["fights"],"per_s",round(run["battles_per_second"],2),flush=True)
    assert menus
    raw=RAW/("dev-timing-menus-preview.json.gz" if opt.quick else "dev-timing-menus.json.gz")
    save(raw,menus)
    stats=micro(menus)
    estimate=training_cost()
    stats.update(train_capacity=estimate, raw_menus=bind(raw))
    p,lane,_,_=native_context()
    sizes={"old":sum(x.nelement()*x.element_size() for x in lane.sc.model.parameters())}
    for arch in ("T0","T1"):
        model=initialized(arch,lane.sc.model)
        sizes[arch]=sum(x.nelement()*x.element_size() for x in model.parameters())
    out=OUT/("performance-preview.json" if opt.quick else "performance.json")
    save(out,dict(schema=SCHEMA,rules=FPS,base=BASE,panel_sha256=fingerprint, provisional=opt.quick,
                  panel=[dict(seed=e["job"]["seed"],offset=len(e["job"]["prefix"]),enc=e["job"]["enc"],
                              room=e["job"]["room"]) for e in panel], cpu=os.environ.get("PROCESSOR_IDENTIFIER"),
                  torch=torch.__version__, parameter_bytes=sizes, parity=record_parity(runs),
                  arms=runs, micro=stats, elapsed=perf_counter()-original))
    print("Performance complete", out, flush=True)


if __name__=="__main__":
    main()
