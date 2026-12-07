"""Run the frozen public C bridge with only the Value module replaced."""
from collections import Counter
from concurrent.futures import Future, ThreadPoolExecutor
from copy import deepcopy
import threading
from time import perf_counter, time

import numpy as np
import torch

from capacity_paths import ASSET, OUT, RAW, REPO, cutoff, read, receipt, save, sha
from model import ARMS, initialize, load_deploy, old_weights
from optimize import save_torch, stats, sync
from study_paths import FAST, HARD, LEARN, PINS, V2, pinned
import pipeline
from pipeline import Lane, Native, digest, p, selected


def assets():
    build = read(FAST / "build-compact.json")["O64"]
    jb = read(LEARN/"dev-Hard-J-B-2048-O96.json")["identity"]["weight"]
    history = read(V2/"acceptance.json")["model"]["checkpoint"]
    night = REPO/"experiments/m1-rep-12-temp-2c-night/first"
    stage_b = read(night/"value/B/points/16384.json")["deployment"]
    stage_b = dict(stage_b, path="experiment-logs/rep12-temp-2c-night/first/"+stage_b["path"])
    source = dict(old_C=PINS["value"], J_B_2048=jb, T0=history["T0"], T1=history["T1"], TEMP_2C_B_16384=stage_b,
                  U5313=PINS["combat"], B_XL_32000=PINS["card_rewards"], REP5=PINS["outside"],
                  REP5_metadata=PINS["outside_metadata"], O96=dict(path=build["binary"], sha256=build["sha256"]),
                  independent=PINS["greedy"])
    for pin in source.values():
        pinned(pin)
    assert sha(p.native.W/"capacity.bin") == source["U5313"]["sha256"]
    assert sha(p.native.OUTSIDE/"capacity.bin") == source["REP5"]["sha256"]
    assert sha(p.native.OUTSIDE/"capacity.json") == source["REP5_metadata"]["sha256"]
    assert p.native.PINS["frozen_best"]["sha256"] == source["B_XL_32000"]["sha256"]
    from checkpoints_v2 import initial
    old = old_weights()[0]
    historical = initial().base.state_dict()
    assert all(torch.equal(old[name], value) for name, value in historical.items())
    return source


def lane_for(model):
    lane = Lane("O96", "compact")
    forward = model.forward

    def measured(table, indices, groups):
        lane.shapes[indices.shape[0], indices.shape[1], groups] += 1
        start = perf_counter()
        pred = forward(table, indices, groups)
        lane.clock["c_forward_ns"] += round((perf_counter()-start)*1e9)
        return pred

    model.forward = measured
    lane.sc.model = model
    return lane


def menu_rank(values, ends):
    active = [i for i, b in enumerate(ends) if not b.get("terminal") or b["hp"]>0]
    return sorted(active or list(range(len(ends))), key=values.__getitem__, reverse=True)


def diffs(changes):
    arr = np.asarray(changes, np.float64)
    return dict(n=len(arr), mean_abs_HP=float(np.abs(arr).mean()), rms_HP=float(np.mean(arr**2)**.5),
                max_abs_HP=float(np.abs(arr).max()))


def fixed_menus():
    archive = read(FAST/"archive.json")
    index = FAST/"asset-index.json.gz"
    assert sha(index) == archive["archive_index"]["sha256"]
    refs = [r for r in read(index) if "/acceptance/O96/original/" in r["path"]]
    sources, menus = [], []
    from fast1_paths import PANEL
    for pin in refs:
        path = ASSET/pin["path"]
        seed = int(path.name.split(".")[0])
        if seed not in PANEL[:4]:
            continue
        data = read(pinned(pin))
        request = [(q, a) for q,a in data["input"] if "c_menu" in q]
        scored = [m for m in data["menus"] if "chosen" in m or "score_only" in m]
        for q_a, m, w in zip(request, scored, data["scores"], strict=True):
            q, a = q_a
            assert q["c_menu"] == m["options"] and a == m.get("chosen", m.get("score_only"))
            menus.append((str(seed)+"/"+str(m["step"]), q, w, a))
        sources.append(pin)
    assert len(sources)==4 and menus
    return sources, menus


def fixed():
    old, _ = old_weights()
    source = assets()
    save(OUT/"frozen-assets.json", source)
    references, menus = fixed_menus()
    cfg = read(OUT/"acceptance-contract.json")
    prec = [("cpu", torch.float64), ("cpu", torch.float32)]
    if torch.cuda.is_available():
        prec.append(("cuda", torch.float32))
    # Materialize each exact FAST-1 menu once from the original public bridge.
    captured = []
    old_lane = lane_for(initialize(old,"W40")[0].eval())
    old_lane.clock = Counter()
    original = old_lane.sc.model.forward
    target = []

    def capture(table, idx, groups):
        from batch_client import compact
        tab, ids = compact(table, idx)
        target.append((torch.from_numpy(tab), torch.from_numpy(ids), groups))
        return original(table, idx, groups)

    old_lane.sc.model.forward = capture
    for key, q, scores, choice in menus:
        target.clear()
        ans, values = old_lane.score(q)
        assert ans == choice and values == scores, key
        captured.append(next(iter(target), None))
    old_lane.close()

    records, deployment = {}, {}
    raw = {}
    for device, dtype in prec:
        kind = f"{device}-{'fp64' if dtype == torch.float64 else 'fp32'}"
        data = [None if x is None else (x[0].to(device, dtype=dtype), x[1].to(device), x[2]) for x in captured]
        output = {}
        raw[kind] = {}
        for arm in ARMS:
            model = initialize(old, arm,dtype)[0].eval().to(device)
            if kind == "cpu-fp32":
                target_pin = save_torch(f"checkpoints/{arm}-init.pt", dict(
                    identity=dict(arm=arm, role="CAPACITY-0-score", updates=0, old_sha256=source["old_C"]["sha256"]),
                    weights=model.state_dict()))
                model, _ = load_deploy(ASSET/target_pin["path"],target_pin["sha256"])
                deployment[arm] = target_pin
            vals, full_us, single_us, bridge_us, live = [], [], [], [], []
            with torch.inference_mode():
                for inp in [x for x in data if x is not None][:16]:
                    model(*inp)
                sync(device)
                for (key, q, _, _), inp in zip(menus, data, strict=True):
                    ends = [o["end"] for o in q["c_menu"]]
                    if inp is None:
                        v = []
                    else:
                        started = perf_counter()
                        prediction = model(*inp)
                        sync(device)
                        full_us.append((perf_counter()-started)*1e6)
                        v = prediction.tolist()
                        started = perf_counter()
                        model(inp[0], inp[1][:1], inp[2])
                        sync(device)
                        single_us.append((perf_counter()-started)*1e6)
                    predictions = iter(v)
                    vals.append([b["hp"] if b.get("terminal") else b["hp"]-next(predictions) for b in ends])
                    live.append(v)
            if kind == "cpu-fp32":
                lane = lane_for(model)
                lane.clock = Counter()
                for _ in range(2):
                    for _, q, _, _ in menus:
                        before = lane.clock["c_encode_pack_other_ns"]
                        lane.score(q)
                        bridge_us.append((lane.clock["c_encode_pack_other_ns"]-before)/1e3)
                lane.close()
            raw[kind][arm] = vals
            deltas, pairs = [], []
            reorders, all_reorders, chosen, near, flips = 0, 0, 0, 0, []
            reference = raw[kind]["W40"]
            for (key, q, _, _), old_v, new_v in zip(menus, reference, vals, strict=True):
                ends = [o["end"] for o in q["c_menu"]]
                d = np.asarray(new_v)-old_v
                deltas.extend(d)
                i,j = np.triu_indices(len(d),1)
                pairs.extend(d[i]-d[j])
                old_order, new_order = menu_rank(old_v,ends), menu_rank(new_v,ends)
                reorders += old_order != new_order
                all_reorders += sorted(range(len(d)),key=old_v.__getitem__,reverse=True) != sorted(
                    range(len(d)),key=new_v.__getitem__,reverse=True)
                if len(old_order)>1:
                    gap = old_v[old_order[0]]-old_v[old_order[1]]
                    near += gap <= cfg["near_tie_HP"]
                if new_order[0]!=old_order[0]:
                    chosen += 1
                    gap = old_v[old_order[0]]-old_v[new_order[0]]
                    flips.append(dict(menu=key, old=old_order[0], new=new_order[0], old_gap_HP=gap))
            err = diffs(deltas)
            tol = cfg["fp64_max_absolute_HP"] if dtype==torch.float64 else cfg["fp32_max_absolute_HP"]
            assert err["max_abs_HP"] <= tol and all(f["old_gap_HP"] <= cfg["near_tie_HP"] for f in flips)
            if dtype == torch.float32:
                assert err["rms_HP"] <= cfg["fp32_rms_HP"]
            cpu_error = None
            if kind == "cuda-fp32":
                cpu_error = diffs([a-b for x,y in zip(raw["cpu-fp32"][arm],vals,strict=True)
                                   for a,b in zip(x,y,strict=True)])
                assert cpu_error["max_abs_HP"] <= cfg["initial_cpu_gpu_fp32_max_absolute_HP"]
            output[arm] = dict(parameters=ARMS[arm][1], scoring_error=err, all_pair_delta_error=diffs(pairs),
                               rank_changes=reorders, full_rank_changes=all_reorders,
                               argmax_flips=chosen, near_ties=near, flips=flips,
                               menu_forward_us=stats(full_us), isolated_C_us=stats(single_us),
                               cpu_pack_us=stats(bridge_us) if bridge_us else None, cpu_gpu_error=cpu_error)
        records[kind] = output
    rows = [dict(menu=key, old_scores=old_v, old_choice=choice,
                 actions=[o["actions"] for o in q["c_menu"]],
                 endpoint_hashes=[digest(o["end"]) for o in q["c_menu"]],
                 terminal=[bool(o["end"].get("terminal")) for o in q["c_menu"]])
            for key,q,old_v,choice in menus]
    raw_file = RAW/"fixed-menu-scores.json.gz"
    save(raw_file, dict(menus=rows, scores=raw))
    save(OUT/"fixed-menus.json", dict(source=references, menu_count=len(menus),
         all_candidates=sum(len(r["terminal"]) for r in rows), terminal=sum(sum(r["terminal"]) for r in rows),
         menu_sizes=dict(Counter(len(r["actions"]) for r in rows)),
         scored_shapes=dict(Counter("x".join(map(str, (*a[1].shape,a[2]))) for a in captured if a)),
         entity_histogram=dict(Counter(int(n) for a in captured if a for n in (a[1]!=0).sum(1))),
         results=records, raw=receipt(raw_file), deployment=deployment))
    print("initialization fixed FAST-1 menu proof", len(menus), "menus", flush=True)


def entries():
    freeze = read(REPO/"experiments/m1-rep-12-temp-2b/first/panel-freeze.json")
    hard = HARD/"panel.json"
    natural = HARD/"natural-panel.json"
    assert freeze["panel_hashes"] == {"Hard": sha(hard), "Natural": sha(natural)}
    screen = freeze["screens"]
    hard_panels = read(hard)["panels"]
    rows = [*hard_panels["Elite"], *hard_panels["Boss"], *read(natural)["panels"]["Natural"]]
    from panel_contract import key
    keys = {key(e): e for e in rows}
    # Frozen ordering, before inspecting any pilot outcome.
    return [keys[tuple(x)] for x in screen["Hard"][:16]+screen["Natural"][:8]]


def native():
    from battle import force_replay, result as verified_battle
    from guard import cpu
    source = assets()
    fixed = read(OUT/"fixed-menus.json")
    pinned_exe, proof_exe = pinned(source["O96"]), pinned(source["independent"])
    pipeline.RAW = p.native.LOG = p.wire.LOG = RAW
    jobs = entries()
    output = {}
    for state, lanes in (("init",1),("init",4),("trained-B",4)):
        for arm in ARMS:
            if time() >= cutoff("research_stop"):
                raise TimeoutError("Research allocation closed with native jobs pending")
            if state == "init":
                pin = fixed["deployment"][arm]
            else:
                result = read(OUT/"optimization"/f"{arm}-B.json")
                pin = result["deployment"]
            prototype, _ = load_deploy(ASSET/pin["path"],pin["sha256"])
            local, workers = threading.local(), []
            start_cpu, start = cpu(), perf_counter()

            def play(entry):
                if not hasattr(local, "bridge"):
                    local.bridge = lane_for(deepcopy(prototype))
                    assert local.bridge.exe == pinned_exe
                    local.native = Native(pinned_exe, True)
                    workers.append(local.native)
                lane = local.bridge
                lane.clock = Counter()
                req = dict(entry["job"],open=True,search=True,transition_limit=96)
                now = perf_counter()
                w, menus, _ = local.native.run(req, lane.score, lane.outer, lane.clock)
                f, = w["settled"]
                assert w["status"] in ("BattleVictory","Death","Boss1Clear")
                assert (f["room"],f["enc"],f["entry"],f["before"]) == (req["room"],req["enc"],entry["entry"],entry["before"])
                logs = w["search_log"]
                assert all(m["stats"]["steps"]<=96 and not m["stats"].get("invalid",0) for m in logs)
                routes = []
                scored = iter(menus)
                for m in logs:
                    row = dict(step=m["step"], count=m["count"], reference=m["has_reference"], stats=m["stats"],
                               deployed="chosen" in m, fallback="chosen" not in m, paths=[o["actions"] for o in m["options"]])
                    if "chosen" in m or "score_only" in m:
                        opts, index, score = next(scored)
                        assert selected(score,[o["end"] for o in opts]) == index
                        row.update(index=index, scores=score, terminal=sum(bool(o["end"].get("terminal")) for o in opts))
                    routes.append(row)
                assert next(scored, None) is None
                return w, dict(seed=req["seed"], room=f["room"], encounter=f["enc"], hp=f["hp"],
                               played_s=perf_counter()-now, counters=dict(lane.clock),
                               actions=f["actions"], tape=w["tape"], menus=routes,
                               native_generate_ns=sum(m["generation_ns"] for m in logs))

            try:
                with ThreadPoolExecutor(lanes) as pool:
                    played, rows = zip(*pool.map(play,jobs),strict=True)
            finally:
                for worker in workers:
                    worker.close()
            play_end = perf_counter()
            proofs = force_replay(p, proof_exe, [e["job"] for e in jobs], played)
            for e, w, audit, row in zip(jobs,played,proofs,rows,strict=True):
                assert w["hash"] == audit["hash"] and w["settled"] == audit["settled"]
                checked = verified_battle(e,w,audit,{})
                row["proof"] = digest(audit["settled"])
                assert checked["verified"]
            check_end = perf_counter()
            key = f"{state}-{lanes}-{arm}"
            raw_file = RAW/"native"/f"qualified-{key}.json.gz"
            save(raw_file, rows)
            output[key] = dict(play_s=play_end-start, proof_s=check_end-play_end, cpu_s=cpu()-start_cpu,
                               battles=len(rows), battles_s=len(rows)/(play_end-start),
                               p50_p95_s=stats([r["played_s"] for r in rows]),
                               scored=sum("scores" in m for r in rows for m in r["menus"]),
                               fallback=sum(m["fallback"] for r in rows for m in r["menus"]),
                               terminal=sum(m.get("terminal",0) for r in rows for m in r["menus"]),
                               transitions=sum(m["stats"]["steps"] for r in rows for m in r["menus"]),
                               deployment=pin,
                               counters={name:sum(r["counters"].get(name,0) for r in rows)
                                         for name in set().union(*(r["counters"] for r in rows))},
                               raw=receipt(raw_file))
            baseline = output.get(f"init-{lanes}-W40", output.get("init-4-W40"))
            base = read(ASSET/baseline["raw"]["path"])
            output[key]["same_actions_as_initial_W40"] = sum(a["actions"]==b["actions"] for a,b in zip(rows,base,strict=True))
            output[key]["same_world_tape_as_initial_W40"] = sum(a["tape"]==b["tape"] for a,b in zip(rows,base,strict=True))
            output[key]["initial_shared_work"] = sum(
                [(m["step"],m["paths"],m["stats"]) for m in a["menus"]] ==
                [(m["step"],m["paths"],m["stats"]) for m in b["menus"]] for a,b in zip(rows,base,strict=True))
            output[key]["initial_deployed_choice_changes"] = sum(
                (m["index"] != n["index"]) for a,b in zip(rows,base,strict=True)
                for m,n in zip(a["menus"],b["menus"]) if m["deployed"] and n["deployed"]
                and (m["step"],m["paths"]) == (n["step"],n["paths"]))
            save(OUT/"native.json",dict(assets=source, results=output))
            print(key, output[key]["battles_s"], output[key]["same_actions_as_initial_W40"], flush=True)


def gpu_batch():
    """Reuse the FAST-1 batching kernel on complete, authenticated public menus."""
    from batch_client import compact
    from service import Engine
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for the batch scorer")
    _, menus = fixed_menus()
    fixed = read(OUT/"fixed-menus.json")
    dest = fixed["raw"]
    nets = read(pinned(dest))["scores"]["cuda-fp32"]
    old, _ = old_weights()
    lane = lane_for(initialize(old,"W40")[0].eval())
    lane.clock = Counter()
    data = []
    current = -1
    clock = perf_counter
    def capture(tab, idx, groups):
        table, inverse = compact(tab, idx)
        data.append((current, table, inverse, groups))
        return torch.zeros(len(idx))
    lane.sc.model.forward = capture
    for current, (_,query,_,_) in enumerate(menus):
        lane.score(query)
    lane.close()
    engine = Engine("cuda",8,0,1,False)
    result = {}
    for arm in ARMS:
        pin = fixed["deployment"][arm]
        engine.net = load_deploy(ASSET/pin["path"],pin["sha256"])[0].cuda()
        arm_out = result[arm] = {}
        for width in (1,4,8):
            collected, errors = [], []
            batches = [data[i:i+width] for i in range(0,len(data),width)]
            for k, items in enumerate(batches[:3]+batches):
                begin = clock()
                request = [(int(begin*1e9), item, Future()) for item in items]
                summary = engine.evaluate(request)
                summary["wall_us"] = (clock()-begin)*1e6
                if k < len(batches[:3]):
                    continue
                collected.append(summary)
                for (_, (index, _, _, _), future) in request:
                    ends = [o["end"] for o in menus[index][1]["c_menu"]]
                    expected = [b["hp"]-score for b,score in zip(ends,nets[arm][index],strict=True)
                                if not b.get("terminal")]
                    errors.extend(np.frombuffer(future.result(),np.float32)-expected)
            assert max(map(abs,errors)) <= .001
            arm_out[str(width)] = dict(batches=len(collected), menus=sum(r["menus"] for r in collected),
                C=sum(r["rows"] for r in collected),
                menus_s=len(data)/(sum(r["wall_us"] for r in collected)/1e6),
                components={k:stats([r[k]/1000 for r in collected])
                            for k in ("pack_ns","h2d_ns","forward_ns","d2h_ns","return_split_ns")},
                wall_us=stats([r["wall_us"] for r in collected]), error=diffs(errors))
        print("batched CUDA",arm,flush=True)
    save(OUT/"gpu-batches.json",dict(results=result, source_sha256=fixed["raw"]["sha256"],
                                    tf32=False, precision="float32", warmup_batches=3))
