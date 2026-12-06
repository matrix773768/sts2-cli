"""Schedule native K16 shards and retain proof-bearing receipts."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from math import ceil
from multiprocessing import set_executable
from time import perf_counter, time
from traceback import format_exc
import os

from large_paths import ARM, DRAWS, OUT, RAW, ROLL_BUDGET, ROOMS, open_pin, pin, read, save
from loop1_roster import rank
from guard import cpu
from pipeline import digest
from estimate import get, verify
import loop1_play as native

LANES, BLOCK = 12, 6
WAVE = LANES * BLOCK


def configure():
    native.OUT, native.RAW, native.LANES = OUT, RAW, LANES


def start():
    configure()
    native.start()


def pool():
    if worker := os.environ.get("LOOP1_WORKER_PYTHON"):
        set_executable(worker)
    return ProcessPoolExecutor(LANES, initializer=start)


def policy(arm, gen, weight):
    return dict(arm=arm, gen=gen, weight=weight, roll=ROLL_BUDGET, draws=DRAWS,
                condition_namespace="loop2-large-conditions-v1", kind="production")


def timed_task(path, identity, entries):
    try:
        return native.shard(path, identity, entries, True)
    except Exception:
        failure = (RAW / path).with_suffix(".failure.json.gz")
        save(failure, dict(policy=identity, entrances=entries, traceback=format_exc()))
        raise


def witness(identity, first):
    native.load_policy(identity["weight"])
    root = first["root"]
    native.LIVE.roll = ROLL_BUDGET
    native.LIVE.snapshot = 0
    recovered, _, _ = native.LIVE.run(dict(root["job"], one_step=True, audit_capture=True,
                                         audit_root_public=True, transition_limit=96))
    assert recovered["audit_root_public"]==first["public"]
    menu, = recovered["search_log"]
    assert menu["options"]==first["menu"]["options"] and menu["scores"]==first["menu"]["scores"]
    assert menu["chosen"]==first["menu"]["chosen"]
    chosen = next(r for r in first["mix"]["routes"] if not r["endpoint"].get("terminal"))
    seed = first["keys"][0]
    # A fresh native recovery of the physical prefix establishes the production snapshot result.
    a, replay = get(native.LIVE, root, chosen, seed, first["public"])
    changed, _ = get(native.LIVE, root, chosen, seed, first["public"], perturb=(seed+1) % (1<<63))
    assert replay is not None
    for field in ("status", "fight", "first_research_step", "first_research_menu"):
        assert a[field] == changed[field]
    verify(native.LIVE, [a], [replay])
    assert a["verified"]
    initial = next(x for x in first["labels"] if x["candidate"] == chosen["id"] and x["sample"] == seed)
    assert initial["fight"] == a["fight"]
    return dict(root=root["id"], sample=seed, paired_scramble_first=(seed+1) % (1<<63), proof=a["proof"],
                physical_snapshot_exact=True)


def compact(row):
    keep = {k: row[k] for k in ("seed", "offset", "room", "deck", "verified", "proof", "provenance", "search")}
    keep["fight"] = {k: row["fight"][k] for k in ("hp", "cs", "win", "potions")}
    keep["no_group"] = row["no_group"]
    if group := row.get("group"):
        assert group["root_searches"] == 1 and group["gen"] == 96 and group["roll"] == ROLL_BUDGET
        assert group["nominal"] == 2*DRAWS and len(set(group["keys"])) == DRAWS
        assert group["menu"]["has_reference"] and len(group["mix"]["routes"]) == 2
        labels = group["labels"]
        assert all(x["verified"] for x in labels)
        keep["group"] = dict(root=group["root"], public={"deck": group["public"]["deck"], "board": group["public"]["board"]},
                             keys=group["keys"], nominal=group["nominal"], mix=group["mix"], labels=[
                                 dict(candidate=q["candidate"], i=q["i"], sample=q["sample"],
                                      verified=q["verified"], proof=q["proof"],
                                      fight={k:q["fight"][k] for k in ("hp","win","potions")},
                                      suffix_C=len(q["fight"]["cs"])) for q in labels])
    return keep


def produce(work, roster, used, desired, identity, stop, allow_more=None):
    gen, arm = identity["gen"], identity["arm"]
    name = f"gen-{gen:02}" if arm == ARM else arm.lower()
    output = OUT / f"{name}-production.json"
    wave_dir = RAW / "production" / name
    started = perf_counter()
    start_cpu, collect_seconds = cpu(), 0.
    inventory, attempts = Counter(), Counter()
    coverage, selected_by_room = Counter(), Counter()
    selected, world_rows, spaces = [], [], []
    phases = Counter()
    reasons = Counter()
    refs = []
    stage_seen = set()
    probe = None

    def collect(ref, expected):
        nonlocal collect_seconds, probe
        tick = perf_counter()
        piece = read(open_pin(ref))
        assert piece["policy"] == identity and piece["entrances"] == digest(expected)
        phases.update(native_worker_s=piece["work_seconds"], entrance_worker_s=piece["entrance_seconds"],
                      native_verify_worker_s=piece["proof_seconds"], open_write_hash_worker_s=ref.get("write_s", 0.))
        for row, token in zip(piece["rows"], expected, strict=True):
            seed = row["seed"]
            assert row["verified"] and seed not in stage_seen and row["provenance"] == token
            stage_seen.add(seed)
            room = token["room"]
            inventory[token["origin"]] += 1
            attempts[room] += 1
            phases.update(natural_elapsed_worker_s=row["timing"]["play_s"], root_elapsed_worker_s=row["root_overhead_s"])
            if group := row.get("group"):
                assert group["weight"] == identity["weight"]
                phases["O96_native_root_worker_s"] += group["gen_native_ns"] / 1e9
                phases["conditional_elapsed_worker_s"] += row["conditional_s"]
                coverage[room] += 1
                if selected_by_room[room] < desired[room]:
                    selected.append(dict(id=group["root"]["id"], room=room, seed=seed,
                                         key_sha=digest(group["keys"]), shard=ref["path"]))
                    selected_by_room[room] += 1
                if probe is None:
                    probe = group
                reasons["verified_group"] += 1
            else:
                reasons[row["no_group"]] += 1
            world_rows.append(compact(row))
        collect_seconds += perf_counter()-tick

    def status(complete=False, reason=None):
        return dict(policy=identity, required=desired, selected=selected, qualified=dict(coverage), attempted=dict(attempts),
                    source_counts=dict(inventory), worlds=len(world_rows), files=refs, slates=spaces,
                    failures=dict(reasons), complete=complete, reason=reason,
                    cost=dict(wall=perf_counter()-started, cpu=cpu()-start_cpu,
                              driver_shard_read_s=collect_seconds, **phases))

    wave = 0
    while True:
        existing = wave_dir / f"wave-{wave:04}-plan.json.gz"
        missing = Counter(desired) - selected_by_room
        if not missing:
            result = status(True)
            break
        if time()+45 >= stop:
            result = status(reason="production_cutoff")
            break
        if existing.exists():
            plan = read(existing)
            assert plan["policy"] == identity and plan["desired"] == desired
            slate = plan["entries"]
        else:
            # Forecast additional attempts from verified public menu eligibility.
            # No labels or terminal HP enter the root or entrance allocation.
            ratios = {"Ordinary": .51, "Elite": .90, "Boss": .90}
            for room in ROOMS:
                if attempts[room]:
                    ratios[room] = (coverage[room]+16*ratios[room])/(attempts[room]+16)
            need = {room: ceil(missing[room]/max(.2,ratios[room])) for room in missing}
            total = sum(need.values())
            cap = WAVE * 2
            if total > cap:
                need = {r: max(1, int(n*cap/total)) for r,n in need.items()}
            slate = roster.take(need, used, gen, wave)
            present = Counter(e["room"] for e in slate)
            if any(present[r] == 0 for r in need) and allow_more is not None and allow_more():
                slate = roster.take(need, used, gen, wave)
            if not slate:
                result = status(reason="isolated_entrances_exhausted")
                break
            save(existing, dict(policy=identity, desired=desired, entries=slate, need=need))
        slate_worlds = {e["seed"] for e in slate}
        assert len(slate_worlds) == len(slate) and used.isdisjoint(slate_worlds)
        used.update(slate_worlds)
        spaces.append(pin(existing))
        for begin in range(0, len(slate), WAVE):
            if time()+45 >= stop:
                break
            batches = [(i, slate[i:min(i+BLOCK, begin+WAVE)]) for i in range(begin, min(begin+WAVE,len(slate)), BLOCK)]
            tasks = [(work.submit(timed_task, f"production/{name}/wave-{wave:04}/{i//BLOCK:03}.json.gz",
                                  identity, z), z) for i,z in batches]
            try:
                for fn, z in tasks:
                    ref = fn.result()
                    collect(ref, z)
                    refs.append(ref)
            except Exception:
                # Record already verified shards even when an independent sibling failed.
                for fn, z in tasks:
                    if not fn.done() or fn.exception() is not None or z[0]["seed"] in stage_seen:
                        continue
                    ref = fn.result()
                    collect(ref, z)
                    refs.append(ref)
                save(output, status(reason="native_production_failure"))
                raise
            save(output, status())
        wave += 1
        print(name, "wave", wave, "worlds", len(world_rows), "selected", len(selected),
              "available", dict(coverage), "elapsed", round(perf_counter()-started,1), flush=True)

    save(output, result)
    raw = RAW / "training" / name / "production-compact.json.gz"
    save(raw, dict(rows=world_rows, selected=selected, policy=identity))
    result = dict(result, compact=pin(raw))
    save(output, result)
    return result, world_rows, probe
