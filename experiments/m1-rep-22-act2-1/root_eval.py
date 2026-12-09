"""Pair native C candidates across two independent folds under frozen B2-NBC continuation."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from multiprocessing.util import Finalize
import os
from statistics import fmean
from time import perf_counter, time
import traceback

from act2_adapt_job import BASE, DOMAINS, POLICY, ROOT, TIERS, open_pin, output, pin, read, save, sha
import native_eval as native
from native22 import Proof, digest, first_world_key, p
from bootstrap22 import screens
from estimate import compare_candidate, sample
from chance_design import rank

LAYER = None


def setup(exe, proof, model, layer):
    global LAYER
    native.setup(exe, proof, model)
    LAYER = Proof(layer, False)
    Finalize(None, LAYER.close, exitpriority=24)


def sources(name, repair):
    report = read(ROOT/name/"result.json")
    plan = read(open_pin(report["plan"]))
    refs = [pin(ROOT/name/"result.json")]
    if repair:
        patch = read(ROOT/repair/"result.json")
        assert read(open_pin(patch["plan"]))["repair_of"] == refs[0]
        refs.append(pin(ROOT/repair/"result.json"))
        report["parts"] += patch["parts"]
    eligible = {tier: defaultdict(list) for tier in TIERS}
    verified_seeds, hard_seeds = set(), set()
    combat_roots = Counter()
    for part in report["parts"]:
        if not any(s["certified"] and (s["entries"] or s["roots"]) for s in part["rows"]):
            continue
        for row in read(open_pin(part["raw"])):
            bundle = row.get("data")
            if bundle is None or not bundle["verified"]:
                continue
            verified_seeds.add(bundle["seed"])
            if row["entries"]:
                hard_seeds.add(bundle["seed"])
            if plan["domain"] == "engineering":
                world = bundle["world"]
                by_room = screens(world, False)
                act2 = {f["step"] for f in world["ov_fights"] if f["entry"]["act"] == 2}
                row["roots"] = [r | {"job": r["job"] | {"act": 2}} for group in by_room.values()
                                for r in group if r["start"] in act2]
            for root in row["roots"]:
                assert root["job"]["act"] == 2
                eligible[root["room"]][root["seed"]].append(root | {"source": part["raw"]})
                combat_roots[root["room"]] += 1
    return eligible, refs, dict(verified_part_worlds=len(verified_seeds), hard_sources=len(hard_seeds),
                                eligible={k: len(v) for k, v in eligible.items()}, candidate_roots=dict(combat_roots))


def roster(eligible, domain, n):
    used = set()
    chosen = {}
    lo, span = DOMAINS[domain]
    for tier in sorted(TIERS, key=lambda k: len(eligible[k])):
        matches = eligible[tier]
        groups = defaultdict(list)
        for seed, roots in matches.items():
            assert lo <= seed < lo+span
            if seed in used:
                continue
            root = min(roots, key=lambda r: rank("act2-1/root", r["id"]))
            groups[root["enc"]].append(root)
        for rows in groups.values():
            rows.sort(key=lambda r: rank("act2-1/roster", r["id"]), reverse=True)
        chosen[tier] = []
        encounter_order = sorted(groups, key=lambda k: rank("act2-1/encounter", k))
        while len(chosen[tier]) < n and any(groups.values()):
            for encounter in encounter_order:
                if groups[encounter] and len(chosen[tier]) < n:
                    chosen[tier].append(groups[encounter].pop())
        assert len(chosen[tier]) == n, (tier, len(chosen[tier]), n)
        used.update(r["seed"] for r in chosen[tier])
    return [r for pair in zip(*(chosen[t] for t in TIERS), strict=True) for r in pair]


def freeze_models(roots, model):
    frozen = p.value()
    frozen.model.load_state_dict(p.torch.load(open_pin(model), map_location="cpu", weights_only=True)["weights"], strict=True)
    frozen.model.eval()
    for root in roots:
        candidates = root["candidates"]
        vals = frozen.values([r["endpoint"] for r in candidates], root["deck"])
        for c, value in zip(candidates, vals, strict=True):
            assert c["endpoint"]["phase"] == "PlayerTurnStart" and c["endpoint"]["terminal"] is None
            c["adapt"] = value
        root["selectors"] = {k: max(candidates, key=lambda r: r[k])["id"] for k in ("b40", "adapt")}


def prep(root):
    lab = native.LAB
    job = root["job"]
    req = [dict(job, search=False, open=True, paired_audit=c["path"], chance_first_c=True)
           for c in root["candidates"]]
    proofs = lab.proof.check(req)
    for c, proof in zip(root["candidates"], proofs, strict=True):
        assert proof["status"] == "verified_first_c", proof["status"]
        assert proof["step"] == len(c["path"])-1 and proof["board"] == c["endpoint"]
    lab.reset_counts(False)
    world, _ = lab.run(dict(job, audit_root_public=True, one_step=True), "B2-NBC")
    assert world["audit_root_public"]["deck"] == root["deck"]
    return world["audit_root_public"], proofs


def continuation(root, candidate, key, public):
    lab = native.LAB
    job = root["job"]
    request = dict(job, audit_force=candidate["path"], paired_sample=key, bootstrap_reference=True,
                   audit_root_public=True, extended=True)
    world, info = lab.run(request, "B2-NBC")
    assert world["audit_root_public"] == public, "conditional root changed a public field"
    assert not info["invalid"] and not info["c_receipts"]
    run = dict(candidate=candidate["id"], key=key, status=world["status"], seconds=info["wall_s"],
               profile=info["native_profile"], B=info["b_receipts"], terminal_events=info["terminal"],
               verified=False, tape=world["tape"], search=[dict(step=q["step"], stats=q["stats"],
                   scores=q.get("scores"), chosen=q.get("chosen"), chance_override=q.get("chance_override"))
                   for q in world["search_log"]])
    if world["status"] not in ("BattleVictory", "Death") or len(world["settled"]) != 1:
        run["failure"] = world["status"]
        return run, None, []
    fight, = world["settled"]
    compare_candidate(candidate, fight, world["search_log"])
    assert all(q["step"] >= len(candidate["path"]) for q in world["search_log"])
    tape = run["tape"] = [a[1] for a in fight["actions"]]
    assert len(tape) == world["steps"]
    outer = dict(job, search=False, open=True, paired_sample=key, paired_audit=tape)
    nested = []
    by_step = {q["step"]: q for q in world["search_log"]}
    for q in info["b_receipts"]:
        step, path = q["step"], q["path"]
        prefix = tape[:step]
        k = first_world_key(job["seed"], len(job["prefix"])+step)
        assert key not in k and [r["key"] for r in q["samples"]] == k
        samples = q["samples"]
        estimate = fmean(r["quote"] for r in samples) if all("failure" not in r for r in samples) else None
        assert estimate == q["quote"]
        assert q["applied"] == (estimate is not None and by_step[step]["scores"][q["chosen"]]-estimate > 1)
        if q["applied"]:
            actual = tape[step:step+len(path)]
            assert actual and actual == path[:len(actual)]
        for r in samples:
            if "failure" not in r:
                nested.append((r, dict(job, search=False, open=True, paired_sample=key, chance_first_c=True,
                     paired_layer_key=r["key"], paired_layer_prefix=prefix, paired_audit=[a[1] for a in r["actions"]])))
    run.update(Y=max(0, fight["hp"]), win=fight["win"], potions=fight["potions"], settlement=fight)
    return run, outer, nested


def check(outer, nested):
    lab = native.LAB
    proof_jobs = [(row, req) for row, req in outer if req is not None]
    if proof_jobs:
        proofs = lab.proof.check([req for _, req in proof_jobs])
        for (row, _), proof in zip(proof_jobs, proofs, strict=True):
            f = row["settlement"]
            assert proof["status"] == "verified" and proof["actions"] == [a[2] for a in f["actions"]]
            assert all(proof[k] == f[k] for k in ("hp", "win", "entry", "potions", "after", "cs"))
            row.update(verified=True, proof=digest(proof))
    if nested:
        lab.audit.proof = LAYER
        try:
            lab.audit.verify(nested)
        finally:
            lab.audit.proof = lab.proof
        assert all(row["verified"] for row, _ in nested), "independent layered conditional mismatch"
    return dict(full=len(proof_jobs), nested=len(nested))


def run_root(item):
    root, keys = item
    begin = perf_counter()
    output_path = output()/"roots"/(root["id"].replace(":", "-")+".json.gz")
    raw = dict(root=root, keys=keys, fold={})
    result = dict(id=root["id"], seed=root["seed"], room=root["room"], encounter=root["enc"], certified=False)
    try:
        public, verified = prep(root)
        raw.update(public=public, deterministic=verified)
        folds, proofs = {}, {}
        for fold, sequence in keys.items():
            outer, nested = [], []
            raw["fold"][fold] = []
            for i, key in enumerate(sequence):
                options = root["candidates"] if i % 2 == 0 else reversed(root["candidates"])
                for candidate in options:
                    row, outer_req, nested_req = continuation(root, candidate, key, public)
                    raw["fold"][fold].append(row)
                    outer.append((row, outer_req))
                    nested.extend(nested_req)
            proofs[fold] = check(outer, nested)
            folds[fold] = {c["id"]: [{k: r[k] for k in ("key", "Y", "win", "potions")}
                                     for r, _ in outer if r["candidate"] == c["id"] and r["verified"]]
                           for c in root["candidates"]}
        result.update(folds=folds, proofs=proofs, certified=all(len(r) == len(keys[k])
                      for k, fold in folds.items() for r in fold.values()), selectors=root["selectors"],
                      candidates=[{k: c[k] for k in ("id", "b40", "adapt")} for c in root["candidates"]])
    except Exception:
        result["error"] = traceback.format_exc()
        print(result["error"][-3200:], flush=True)
        # A failed interactive simulation may still be waiting for a callback reply.
        native.LAB.bridge.close()
    result["seconds"] = perf_counter()-begin
    save(output_path, raw | {"result": result})
    return result | {"raw": pin(output_path)}


def main():
    arg = ArgumentParser(description=__doc__)
    arg.add_argument("source")
    arg.add_argument("model")
    arg.add_argument("--native", default="native-v1")
    arg.add_argument("--layered", default="layered-v1")
    arg.add_argument("--repair")
    arg.add_argument("--pilot", action="store_true")
    arg.add_argument("--acceptance")
    arg.add_argument("--resume")
    arg.add_argument("--workers", type=int, default=8)
    cli = arg.parse_args()
    begin = perf_counter()
    native_build = read(ROOT/cli.native/"artifact.json")
    layered = read(ROOT/cli.layered/"artifact.json")
    assert native_build["proof"] == layered["proof_parent"]
    model = read(ROOT/cli.model/"result.json")["best"]["file"]
    n, k = (1, 1) if cli.pilot else (32, 8)
    if not cli.pilot:
        assert cli.acceptance
        pilot = read(ROOT/cli.acceptance/"result.json")
        assert pilot["certified"] == pilot["assigned"] == 2
        assert read(open_pin(pilot["plan"]))["model"] == model
    domain = "engineering" if cli.pilot else "same-root"
    expected = dict(base=BASE, policy=sha(POLICY), model=model, backend=native_build["binary"],
                    layered=layered["binary"], fold_size=k, validation="FULL")
    results = []
    if cli.resume:
        previous = ROOT/cli.resume
        plan = previous/"plan.json.gz"
        identity = read(plan)
        assert all(identity[field] == value for field,value in expected.items())
        roots, keys = identity["roots"], identity["keys"]
        report = previous/"result.json"
        saved = read(report if report.exists() else previous/"progress.json")
        results = saved["results"]
        assert len(roots) == saved["assigned"] and len(results) < len(roots)
        assert [r["id"] for r in results] == [r["id"] for r in roots[:len(results)]]
        assert all(open_pin(r["raw"]).exists() for r in results)
        identity["resumed"] = pin(plan)
    else:
        eligible, refs, counts = sources(cli.source, cli.repair)
        roots = roster(eligible, domain, n)
        p.torch.set_num_threads(1)
        freeze_models(roots, model)
        keys = {root["id"]: {fold: [sample(root, f"act2-1/{domain}/{fold}", i) for i in range(k)]
                            for fold in ("f1", "f2")} for root in roots}
        flat = [q for folds in keys.values() for seq in folds.values() for q in seq]
        assert len(set(flat)) == len(flat)
        identity = dict(expected, roots=roots, keys=keys, source_refs=refs, coverage=counts,
                        continuation="B2-NBC old B40, U5313/O96/B P-A/K2 >1 HP",
                        selectors="old and adapted maxima over a fixed 2-4 complete-C candidate pool")
    save(output()/"plan.json.gz", identity)
    (output()/"roots").mkdir()
    end = datetime.fromisoformat(os.environ["FAST1_DEADLINE"]).timestamp()
    args = (open_pin(native_build["binary"]), open_pin(native_build["proof"]), model, open_pin(layered["binary"]))
    with ProcessPoolExecutor(max_workers=cli.workers, initializer=setup, initargs=args) as workers:
        for start in range(len(results), len(roots), cli.workers):
            if time() >= end-100:
                break
            selected = roots[start:start+cli.workers]
            results.extend(workers.map(run_root, [(r, keys[r["id"]]) for r in selected]))
            save(output()/"progress.json", dict(results=results, assigned=len(roots)))
            print("roots", len(results), len(roots), "FULL", sum(r["certified"] for r in results), flush=True)
    save(output()/"result.json", dict(plan=pin(output()/"plan.json.gz"), assigned=len(roots), results=results,
                                      certified=sum(r["certified"] for r in results), wall_s=perf_counter()-begin))


if __name__ == "__main__":
    main()
