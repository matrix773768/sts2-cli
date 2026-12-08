"""Freeze menus, collect independent terminal references, and collect short quotations."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing.util import Finalize
from time import perf_counter, time
import traceback

from paths2 import OUT, RAW, TARGETS, cutoff, open_pin, pin, read, save
from chance_design import rank, room
from chance_run import matches
from guard import cpu
from protocol2 import FirstRuntime, make_keys, ordered_candidates

WORKER = None


def init(revision):
    global WORKER
    WORKER = FirstRuntime(revision)
    Finalize(None, WORKER.close, exitpriority=20)


def menu_plan(root):
    public, offer, _, elapsed = WORKER.inspect(root)
    return dict(root=root, public=public, offer=offer, ranked=ordered_candidates(offer), timing=elapsed)


def verify(buffer):
    for row, proof in buffer:
        if proof is None:
            row["verified"] = False
    seconds = WORKER.verify(buffer)
    return [r for r, _ in buffer], seconds


def samples(design, program):
    root, public = design["root"], design["public"]
    candidates = design["ranked"][:design["coverage"]]
    if program in ("full", "extended", "precision"):
        if program in ("full", "precision"):
            candidates = candidates[:4]
        else:
            candidates = candidates[4:]
        batches = (("selection", "P-H", False), ("holdout", "P-H", False))
    else:
        batches = [("short", "P-A", True)]
        if design["alternate"]:
            batches += [("short", p, True) for p in ("P-S", "P-H")]
    frozen, menu, _ = WORKER.fixed_menu(root)
    assert frozen == public and menu["count"] == 0
    assert menu["actor"] == design["ranked"][0]["path"][0]
    record = {}
    for fold, policy, short in batches:
        keys = (make_keys(root,fold,32)[16:] if program=="precision" else design["keys"][fold])
        tick = perf_counter()
        if policy == "P-A":
            branch_set = candidates
            cached, offer, buffer, seconds = WORKER.inspect(root, candidates, keys, trace=True)
            assert cached == public and offer == design["offer"]
        else:
            buffer = []
            branch_set = candidates[:4] if program == "short" else candidates
            for i, key in enumerate(keys):
                for c in branch_set:
                    result, proof = WORKER.rollout(root, c, key, public, policy, short=short,
                                                   witness=short and (i in (0, 1)))
                    result["i"] = i
                    buffer.append((result, proof))
            seconds = perf_counter()-tick
        rows, proof = verify(buffer)
        assert len(rows) == len(keys) * len(branch_set)
        record[policy if short else fold] = dict(keys=keys, rows=rows, play_s=seconds, proof_s=proof)
    return dict(data=record)


def engineering(design):
    root, candidates = design["root"], design["ranked"][:4]
    keys = make_keys(root, "engineering", 2)
    public, _, fast, seconds = WORKER.inspect(root, candidates, keys, trace=True)
    short, proof_s = verify(fast)
    comparisons, perturbations, rejected = [], [], []
    for item in short:
        candidate = next(c for c in candidates if c["id"] == item["candidate"])
        key = item["key"]
        original, proof = WORKER.rollout(root, candidate, key, public, "P-A", witness=True)
        verify([(original, proof)])
        fields = ["actions", "first_c", "terminal", "status", "quote"]
        equal = all(item.get(f) == original.get(f) for f in fields) and (
            item.get("events") == original["witness"]["events"])
        comparisons.append(dict(candidate=candidate["id"], key=key, equal=equal,
                                cached=item, reference=original))
        for perturb in (("rng", "order") if len(public["board"]["bag"]) >= 2 else ("rng",)):
            changed, _ = WORKER.rollout(root, candidate, key, public, "P-A", witness=True, perturb=perturb)
            perturbations.append(dict(candidate=candidate["id"], key=key, mode=perturb,
                 equal=all(original.get(f) == changed.get(f) for f in fields) and
                 original["witness"]["events"] == changed["witness"]["events"]))
        if item["status"] == "FirstC" and len(rejected) == 0:
            full, full_proof = WORKER.rollout(root, candidate, key, public, "P-H", short=False)
            verify([(full, full_proof)])
            tape = [a[1] for a in full["actions"]]
            if matches(item, full) and len(tape) > len(item["actions"]):
                bad, = WORKER.proof.check([dict(full_proof, paired_audit=tape[:len(item["actions"])+1],
                                               chance_first_c=True)])
                rejected.append(dict(status=bad["status"], exact_board=bad.get("board")==item["first_c"]["board"]))
    return dict(pairs=comparisons, perturbations=perturbations, rejected=rejected, play_s=seconds, proof_s=proof_s)


def cost(design):
    root = design["root"]
    candidates = design["ranked"][:4]
    order = [0,2,4,8,16]
    shift = rank("chance2-cost-order",root["id"])[0]%len(order)
    evidence = {}
    for k in order[shift:]+order[:shift]:
        keys = design["keys"]["short"][:k]
        _,_,buffer,wall = WORKER.inspect(root,candidates if k else (),keys)
        rows,proof = verify(buffer)
        evidence[k] = dict(wall_s=wall,proof_s=proof,certified=sum(r["verified"] for r in rows),
                           samples=len(rows),physical=sum(r["physical"] for r in rows))
    return dict(timing=evidence,candidates=len(candidates))


def work(program, stage, item):
    root = item if program == "menus" else item["root"]
    path = RAW/"roots"/stage/program/(root["id"].replace(":", "-")+".json.gz")
    if path.exists():
        return pin(path), read(path)
    start = perf_counter()
    try:
        operation = {"menus":menu_plan,"engineering":engineering,"cost":cost}.get(program)
        if operation is None:
            operation = lambda d: samples(d,program)
        result = operation(item)
    except Exception:
        result = dict(error=traceback.format_exc())
        WORKER.reset()
    result.update(id=root["id"], seed=root["job"]["seed"], room=room(root["job"]), wall_s=perf_counter()-start)
    save(path, result)
    return pin(path), result


def dispatch(program, stage, items, lanes, revision):
    t, c = perf_counter(), cpu()
    pending, finished = {}, []
    agenda = iter(items)
    duration = 0.

    def send(pool):
        if time() + max(40, 2*duration) >= cutoff("assignment"):
            return
        item = next(agenda, None)
        if item is not None:
            job = pool.submit(work, program, stage, item)
            pending[job] = item["id"] if program == "menus" else item["root"]["id"]

    with ProcessPoolExecutor(lanes, initializer=init, initargs=(revision,)) as pool:
        for _ in range(lanes):
            send(pool)
        while pending:
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in done:
                ref, result = future.result()
                assert pending.pop(future) == result["id"]
                if "data" in result:
                    samples = [q for b in result.pop("data").values() for q in b["rows"]]
                    result.update(trials=len(samples), verified=sum(q["verified"] for q in samples),
                                  outcomes=Counter(q["status"] for q in samples),
                                  failed=Counter(q.get("failure","no proof") for q in samples if not q["verified"]))
                finished.append((ref, result))
                if "error" not in result:
                    duration = duration*.85+result["wall_s"]*.15 if duration else result["wall_s"]
                if len(finished)%4 == 0 or "error" in result:
                    print(stage, program, len(finished), len(items), round(duration, 2),
                          result.get("error", "")[-1300:], flush=True)
                send(pool)
    return finished, dict(wall_s=perf_counter()-t, cpu_s=cpu()-c, workers=lanes)


def plan(program, stage, source, lanes, revision):
    if program == "menus":
        items = read(source)["roots"]
    else:
        menu_file = OUT/f"{stage}-menus.json"
        items = read(menu_file)["frozen"]
        if program in ("engineering","cost"):
            items = sorted(items,key=lambda x:rank("chance2-"+program,x["root"]["id"]))[:12 if program=="engineering" else 48]
        elif program == "extended":
            items = [x for x in items if x["coverage"] > 4]
        elif program == "precision":
            path = OUT/"precision-all-lock.json"
            frozen = read(path if path.exists() else OUT/"precision-lock.json")
            assert stage=="ind" and frozen["stage"]==stage
            by_id = {r["id"]:r for r in items}
            items = [by_id[i] for i in frozen["roots"]]
    finished, timing = dispatch(program, stage, items, lanes, revision)
    results = dict(stage=stage, programme=program, planned=len(items),
                   completed=len(finished), files=[ref for ref, _ in finished], timing=timing,
                   errors=[dict(ref=ref, id=r["id"], error=r["error"]) for ref, r in finished if "error" in r])
    if program == "menus":
        good = {r["id"]: r for _, r in finished if "error" not in r}
        frozen = [good[x["id"]] for x in items if x["id"] in good]
        extra = sorted((x for x in frozen if len(x["ranked"]) > 4),
                       key=lambda x: rank("chance2-coverage", x["id"]))[:12] if stage == "dev" else []
        alternates = sorted(frozen, key=lambda x: rank("chance2-policy", x["id"]))[:24] if stage == "dev" else []
        coverage_ids = {x["id"] for x in extra}
        alternate_ids = {x["id"] for x in alternates}
        all_keys = []
        for row in frozen:
            row.update(coverage=min(len(row["ranked"]), 8 if row["id"] in coverage_ids else 4),
                       alternate=row["id"] in alternate_ids,
                       keys={fold:make_keys(row["root"], fold, 16) for fold in ("selection", "holdout", "short")})
            all_keys.extend(k for group in row["keys"].values() for k in group)
        assert len(all_keys) == len(set(all_keys))
        results.update(frozen=frozen, input=source.name, coverage=sorted(coverage_ids),
                       alternate=sorted(alternate_ids), all_keys=len(all_keys))
    else:
        counts, failures = Counter(), Counter()
        for _, r in finished:
            counts.update(r.get("outcomes",{}))
            failures.update(r.get("failed",{}))
        results.update(trials=sum(r.get("trials",0) for _,r in finished),
                       verified=sum(r.get("verified",0) for _,r in finished), outcomes=counts, failed=failures)
    file = OUT/f"{stage}-{program}.json"
    if file.exists():
        raise FileExistsError(file)
    save(file, results)
    print(file.name, len(finished), len(results["errors"]), timing, flush=True)


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("program", choices=("menus", "engineering", "full", "short", "extended", "precision", "cost"))
    cli.add_argument("stage", choices=TARGETS)
    cli.add_argument("--lanes", type=int, default=6)
    cli.add_argument("--revision", default="2")
    args = cli.parse_args()
    files = list(OUT.glob(f"source-{args.stage}-*.json.gz"))
    assert len(files) == 1
    plan(args.program, args.stage, files[0], args.lanes, args.revision)
