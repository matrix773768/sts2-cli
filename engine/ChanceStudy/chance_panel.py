"""Build and freeze development and fresh independent public query panels."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from time import perf_counter, time
import threading
import traceback

from chance_design import (FRESH, INDEPENDENT_ROOM_TARGETS, development, is_b, public_pool, rank, room)
from chance_paths import OUT, RAW, cutoff, open_pin, pin, read, save
from chance_runtime import Proof, Runtime, digest, p


def census_rows(world, fight, source):
    """Extract candidate identity and public census without consuming any branch outcomes."""
    offset = fight["entry_step"]
    job = p.full(world["world"], task="C", prefix=world["tape"][:offset], floor=fight["floor"],
                 act=1, enc=fight["enc"], room=fight["room"], boss=fight["boss"], pct=0,
                 measure_prefix=True, audit_root=True)
    acts = [a[1] for a in fight["actions"]]
    logs = [q for q in world["search_log"] if offset <= q["step"] < offset + len(acts)]
    rows = []
    for m in logs:
        step = m["step"] - offset
        if "chosen" in m:
            chosen = m["options"][m["chosen"]]["actions"]
            assert acts[step:step+len(chosen)] == chosen
        else:
            assert m["actor"] == acts[step]
        barrier = next((x for x in m["prefixes"] if x.get("reference") and "event" in x), None)
        rows.append(dict(step=step, turn=m["turn"], count=m["count"], legal=m["legal"],
                         stats=m["stats"], has_reference=m["has_reference"], choice=m.get("chosen"),
                         actor=m["actor"], fallback="chosen" if "chosen" in m else "actor",
                         baseline_binding=m["baseline_binding"], reference_barrier=barrier,
                         menu_digest=digest(m["options"]), score_digest=digest(m.get("scores"))))
    return dict(panel="FreshNatural", job=job, actions=acts, source=source, rows=rows)


def world_record(runtime, tape_proof, seed):
    t = perf_counter()
    world, _, clock = runtime.run(p.full(seed, infer=True, extended=True))
    if world["status"] not in {"Boss1Clear", "Death"}:
        raise ValueError(f"Unsettled source {seed}: {world['status']}")
    compact = p.native.compact(world)
    proof, = p.tape_audit.verify([compact], p.AUDIT, simulator=lambda jobs, _: tape_proof.check(jobs))
    source = dict(world=seed, status=world["status"], compact=compact, proof=proof)
    return dict(source=source, fights=[census_rows(world, f, seed) for f in world["settled"]],
                wall_s=perf_counter()-t, clock=clock)


def run(n, lanes):
    out = OUT / "independent-plan.json.gz"
    if out.is_file():
        raise FileExistsError(out)
    assert 0 < n <= FRESH[1] and lanes >= 1
    passing, completed, failures = [], [], []
    local = threading.local()
    runtimes = []

    def prepare(seed):
        path = RAW / "source" / f"{seed}.json.gz"
        if path.is_file():
            return pin(path), read(path)
        try:
            if not hasattr(local, "runtime"):
                local.runtime = Runtime(short=False)
                local.proof = Proof(p.AUDIT, False)
                runtimes.append((local.runtime, local.proof))
            result = world_record(local.runtime, local.proof, seed)
        except Exception:
            result = dict(seed=seed, error=traceback.format_exc())
            if hasattr(local, "runtime"):
                local.runtime.reset()
        save(path, result)
        return pin(path), result

    t = perf_counter()
    try:
        with ThreadPoolExecutor(lanes) as pool:
            for start in range(FRESH[0], FRESH[0]+n, 32):
                if time()+60 >= cutoff("assignment"):
                    break
                seeds = range(start, min(start+32, FRESH[0]+n))
                for future in as_completed([pool.submit(prepare, seed) for seed in seeds]):
                    source, data = future.result()
                    completed.append(source)
                    if "error" in data:
                        failures.append(data)
                    else:
                        passing.extend(data["fights"])
                roots, rep = public_pool(passing, "Independent", INDEPENDENT_ROOM_TARGETS)
                counts = Counter(room(r["job"]) for r in roots)
                print("source", len(completed), len(failures), dict(counts), round(perf_counter()-t,1), flush=True)
                if all(counts[k] >= v for k,v in INDEPENDENT_ROOM_TARGETS.items()):
                    break
    finally:
        for runtime, proof in runtimes:
            runtime.close()
            proof.close()
    assert not any(not is_b(r["census"]) for r in roots)
    assert not {r["job"]["seed"] for r in roots} & {r["job"]["seed"] for r in development()["roots"]}
    if not roots:
        raise RuntimeError("No completed world batch yielded an independent B root")
    save(out, dict(sources=sorted(completed, key=lambda x:x["path"]), roots=roots,
                   representative=rep[:160], failures=failures, source_range=[FRESH[0], n],
                   cube=dict(Counter(room(x["job"]) for x in roots)), worlds=len(completed),
                   verified_worlds=len(completed)-len(failures), wall_s=perf_counter()-t))


if __name__ == "__main__":
    cli=ArgumentParser()
    cli.add_argument("stage", choices=("development", "independent"))
    cli.add_argument("--worlds", type=int, default=FRESH[1])
    cli.add_argument("--lanes", type=int, default=4)
    args=cli.parse_args()
    if args.stage=="development":
        result=development()
        print("development",len(result["roots"]),Counter(room(x["job"]) for x in result["roots"]),flush=True)
    else:
        run(args.worlds,args.lanes)
