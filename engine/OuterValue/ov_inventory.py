"""Inventory natural proof assets and archive their isolated research lineage."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import gzip
from math import isclose
from time import perf_counter

import orjson
import numpy as np

from ov_paths import ASSET, HERE, OUT, POLICY, RAW, REPO, WEIGHTS, deadline, lineage, open_pin, pin, read, save, sha
from ov_eval import assay_observations, summarize_assays
from ov_labels import compact_coverage, coverage_bank, store_arrays

INPUTS = ("train", "dev", "confirm")


def records(pins):
    for row in pins:
        # The final archive rehashes every declared source. Several inventory
        # functions share each decoded source, so do not hash it again here.
        path = ASSET / row["file"]["path"]
        yield orjson.loads(gzip.decompress(path.read_bytes()))


def compatibility(rows):
    totals = Counter()
    deltas = Counter()
    ledger = Counter()
    examples = {}
    rest_path = {}
    for r in rows:
        w = r["world"]
        outside = {a["step"] + 1: a for a in w["rows"]}
        topology = {f["entry_step"]: f for f in w["settled"]}
        totals["worlds"] += 1
        totals["proof_act"] += r["result"]["verified"]
        totals["proof_B"] += r["result"]["b_label_verified"]
        totals["proof_C"] += r["result"]["c_label_verified"]
        totals["not_natural_end"] += r["status"] not in ("Death", "Boss1Clear")
        totals["terminal_boss_attempt"] += r["status"] == "Death"
        totals["terminal_boss_certified"] += "z" in (r["terminal_boss"] or {})
        smith_root = None
        for outside_row in w["rows"]:
            decision = outside_row["ov"]
            choice = outside_row["menu"][outside_row["action"]]
            if decision["kind"] == "rest":
                smith_root = outside_row if outside_row["ov_post"]["phase"] == "RestSite" else None
            elif decision["kind"] == "smith" and smith_root is not None:
                if choice.startswith("SmithCard {"):
                    e = r["spec"]["epsilon"]
                    row = rest_path.setdefault(e, dict(n=0, minimum_probability=1., witnesses=[]))
                    probability = smith_root["ov"]["p"] * decision["p"]
                    row["n"] += 1
                    row["minimum_probability"] = min(row["minimum_probability"], probability)
                    if len(row["witnesses"]) < 8:
                        row["witnesses"].append(dict(seed=r["spec"]["seed"], upper=smith_root["step"],
                            lower=outside_row["step"], action=choice, upper_p=smith_root["ov"]["p"],
                            conditional_p=decision["p"], path_p=probability))
                smith_root = None
        for entry in w["ov_fights"]:
            step = entry["step"]
            key = entry["room"]
            s = entry["entry"]
            totals["natural_start"] += 1
            ledger[key + "/start"] += 1
            if fight := topology.get(step):
                totals["natural_settled"] += 1
                totals["natural_won"] += fight["win"]
                totals["natural_death"] += not fight["win"]
                totals["natural_potions_consumed"] += fight["potions"]
                ledger[key + ("/win" if fight["win"] else "/death")] += 1
            prior = outside.get(step)
            if prior is None:
                totals["no_immediate_outside_step"] += 1
                continue
            before = prior["ov_pre"]
            if prior["ov_post"] != s:
                totals["direct_post_step_does_not_match"] += 1
            totals["paired_pre_transition"] += 1
            status = "map" if prior["menu"][prior["action"]].startswith("Move {") else "other"
            for name in ("hp", "max", "gold", "deck", "instances", "relics", "native_counters",
                         "potions", "potion_slots", "belt", "monster_visits", "elite_visits"):
                if s[name] != before[name]:
                    deltas[f"{status}/{name}"] += 1
                    examples.setdefault(f"{status}/{name}", (r["spec"]["seed"], step, entry["enc"]))
    return dict(totals=totals, changed=deltas, room=ledger, witnesses=examples, smith_path_probabilities=rest_path,
                contract="natural fight entry after native room transition and combat initialization; keep distinct from OUTER-1")


def surviving_loss_labels(role):
    packed = read(OUT / f"labels-{role}.json")
    fields = defaultdict(list)
    for shard in packed["index"]:
        with np.load(open_pin(shard["tensors"]), allow_pickle=False) as a:
            original = a["original"]
            future = a["future"]
            present = future >= 0
            future = np.maximum(future, 0)
            query = a["query"]
            same = query[original][:, None, :, None] == query[future][:, :, None, :]
            choice = same.argmax(-1)
            keep = same.any(-1) & present[..., None]
            bv_loss = a["bv"][..., 0, 1]
            old = bv_loss[original]
            newer = np.take_along_axis(bv_loss[future], choice, axis=-1)
            fields["query"].append(query[original])
            fields["current_surviving_loss"].append(old)
            fields["future_surviving_loss"].append(np.where(keep, newer, 0.))
            fields["delta_surviving_loss"].append(np.where(keep, newer - old[:, None], 0.))
            fields["common_query"].append(keep)
    path = RAW / "labels" / f"{role}-surviving-loss.npz"
    store_arrays(path, {key: np.concatenate(parts) for key, parts in fields.items()})
    return pin(path)


def scan_chunk(entries):
    records_all = list(records([p for p,_ in entries]))
    balanced = [r for r, (_, include) in zip(records_all, entries, strict=True) if include]
    return coverage_bank(records_all), coverage_bank(balanced), compatibility(records_all), assay_observations(records_all)


def add_cover(total, chunk):
    for e, values in chunk.items():
        if e not in total:
            total[e] = values
            continue
        existing = total[e]
        for field in ("counts", "builds", "cards", "relics", "offers", "picks"):
            existing[field].update(values[field])
        for stage, builds in values["by_stage"].items():
            existing["by_stage"][stage].update(builds)


def add_compatibility(total, chunk):
    if not total:
        total.update(chunk)
        return
    for field in ("totals", "changed", "room"):
        total[field].update(chunk[field])
    for key, witness in chunk["witnesses"].items():
        total["witnesses"].setdefault(key, witness)
    for behavior, group in chunk["smith_path_probabilities"].items():
        old = total["smith_path_probabilities"].setdefault(behavior, dict(n=0, minimum_probability=1., witnesses=[]))
        old["n"] += group["n"]
        old["minimum_probability"] = min(old["minimum_probability"], group["minimum_probability"])
        old["witnesses"].extend(group["witnesses"][:max(0, 8-len(old["witnesses"]))])


def census(role):
    if role == "confirm":
        open_pin(read(OUT / "model-sealed.json")["best"])
    begin = perf_counter()
    receipt = read(OUT / f"production-{role}.json")
    rows = receipt["pins"]
    size = min(Counter(r["spec"]["epsilon"] for r in rows).values())
    output = dict(role=role, source=sha(OUT / f"production-{role}.json"), assigned=receipt["assigned"],
                  produced=len(rows), balanced_n=size)
    assigned = Counter()
    work = []
    for row in rows:
        e = row["spec"]["epsilon"]
        work.append((row, assigned[e] < size))
        assigned[e] += 1
    batch = 8
    queues = [work[i:i+batch] for i in range(0, len(work), batch)]
    all_cover, balanced_cover, compatible = {}, {}, {}
    assays, missing = defaultdict(list), Counter()
    with ProcessPoolExecutor(max_workers=6) as pool:
        for i, (full, equal, check, (values, absent)) in enumerate(pool.map(scan_chunk, queues, chunksize=2)):
            add_cover(all_cover, full)
            add_cover(balanced_cover, equal)
            add_compatibility(compatible, check)
            for k, part in values.items():
                assays[k].extend(part)
            missing.update(absent)
            if (i+1) % 64 == 0:
                print(role, "coverage and compatibility verified", (i+1)*batch, flush=True)
    output.update(cover=compact_coverage(all_cover), balanced_cover=compact_coverage(balanced_cover),
                  compatibility=compatible, terminal_assay=summarize_assays(assays, missing))
    from time import sleep, time
    while not (OUT / f"labels-{role}.json").exists() and time() < deadline("confirm"):
        sleep(4)
    output["surviving_loss_diagnostic"] = surviving_loss_labels(role)
    output["wall_s"] = perf_counter()-begin
    save(OUT / f"inventory-{role}.json", output)
    print(role, "inventory complete", round(output["wall_s"], 2), flush=True)


def archive():
    start = perf_counter()
    from guard import win
    assert not (OUT / "archive.json").exists(), "Archive already finalized"
    official = lineage()
    for name in ("lineage.json", "native-collector.json", "native-proof.json", "model-sealed.json",
                 "confirmation-analysis.json", "engineering.json", "production-freeze.json", "sealed-inference-check.json"):
        assert (OUT / name).exists(), name
    pinned = {}
    jobs = []
    latest_source = {}

    def add_external(entry):
        assert entry["path"] not in pinned or pinned[entry["path"]] == entry, entry["path"]
        if entry["path"] not in pinned:
            open_pin(entry)
            pinned[entry["path"]] = entry

    for role in INPUTS:
        plan = read(OUT / f"plan-{role}.json")
        records_by_world = {r["seed"]: r for r in plan}
        sources = read(OUT / f"production-{role}.json")
        labeled = read(OUT / f"labels-{role}.json")
        if labeled["source"] != sha(OUT / f"production-{role}.json"):
            assert role == "train"
            copy = OUT / "production-train-verified-copy.json"
            assert labeled["source"] == sha(copy)
            alternate = read(copy)
            assert all(alternate[k] == sources[k] for k in ("pins", "assigned", "produced", "stats", "bosses"))
            assert alternate["summed_seconds"].keys() == sources["summed_seconds"].keys()
            assert all(isclose(v, sources["summed_seconds"][k], rel_tol=1.e-12, abs_tol=1.e-9)
                       for k,v in alternate["summed_seconds"].items())
        for record in sources["pins"]:
            assert records_by_world[record["spec"]["seed"]] == record["spec"]
            add_external(record["file"])
            latest_source[role] = max(latest_source.get(role, 0), (ASSET / record["file"]["path"]).stat().st_mtime)
        for shard in labeled["index"]:
            add_external(shard["tensors"])
            add_external(shard["records"])
        add_external(read(OUT / f"inventory-{role}.json")["surviving_loss_diagnostic"])
    for role in ("collector", "proof"):
        native = read(OUT / f"native-{role}.json")
        for k in ("binary", "source", "entry", "module"):
            add_external(native[k])
    seal = read(OUT / "model-sealed.json")
    for k in ("best", "latest"):
        add_external(seal[k])
    for path in sorted(WEIGHTS.glob("*.pt")):
        item = pin(path)
        pinned.setdefault(item["path"], item)
    confirm = read(OUT / "confirmation-analysis.json")
    for k in ("prediction", "fractions", "rankings"):
        add_external(confirm[k])
    refit = OUT / "reference-fit-audit.json"
    if refit.exists():
        fit = read(refit)
        assert fit["current"] == sha(OUT / "confirmation-analysis.json")
        assert fit["prior"] == sha(OUT / "confirmation-first-reference.json")
        for entry in fit["prior_assets"].values():
            add_external(entry)
    for receipt_path in sorted((OUT / "jobs").glob("*.json")):
        entry = read(receipt_path)
        assert entry["active_after"] == 0 and win.process_identity(entry["pid"]) != entry["process_identity"]
        assert entry["deadline"] == deadline("hard")
        p = pin(RAW / entry["log"])
        pinned.setdefault(p["path"], p)
        job = {k: entry[k] for k in ("module", "args", "start", "stop", "exit", "forced", "deadline_fired",
                                     "cpu", "peak_mb", "active_after")}
        job["log"] = p["path"]
        job["wall_s"] = job["stop"] - job["start"]
        samples = entry["samples"]
        gpus = [g for s in samples for g in (s.get("gpus") or [])]
        job["min_available_ram_mb"] = min((s["ram_mb"] for s in samples if s.get("ram_mb") is not None), default=None)
        job["sys_peak_vram_mb"] = max((g["used_mb"] for g in gpus if g.get("used_mb") is not None), default=None)
        jobs.append(job)
    for pattern in ("source/*/*-failure-*.json", "label-journal/*/*.json"):
        for path in sorted(RAW.glob(pattern)):
            item = pin(path)
            pinned.setdefault(item["path"], item)
    assert not list(RAW.glob("source/*/*.writing")) and not list(WEIGHTS.glob("*.writing"))
    assert sha(POLICY) == official["policy"] and seal["policy"] == official["policy"]
    add_external(official["bv64"])
    policy = read(POLICY)
    for entry in (policy["engine"], policy["jb"], policy["b40"], *policy["outside"].values()):
        add_external(entry)
    external = OUT / "external-index.json.gz"
    save(external, list(pinned.values()))
    output = dict(base=official["base"], formal_policy_sha256=official["policy"], bv64=official["bv64"],
                  jobs=jobs, active_job_members=0, external_assets=len(pinned),
                  latest_source_write=latest_source,
                  external_bytes=sum(v.get("bytes", v.get("size", 0)) for v in pinned.values()),
                  external_index_sha256=sha(external), confirm=sha(OUT / "confirmation-analysis.json"),
                  repos={p.relative_to(REPO).as_posix(): sha(p) for p in (*HERE.glob("*.py"), *HERE.glob("*.rs"))},
                  at=datetime.now().astimezone().isoformat(), wall_s=perf_counter()-start)
    save(OUT / "archive.json", output)
    print("archive", output["external_assets"], "assets", len(jobs), "drained jobs", round(output["wall_s"],2), flush=True)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("part", choices=(*INPUTS, "archive"))
    args = parser.parse_args()
    archive() if args.part == "archive" else census(args.part)
