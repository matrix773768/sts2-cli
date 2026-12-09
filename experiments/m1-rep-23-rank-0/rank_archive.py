"""Seal the study receipts, verify immutable assets, and summarize native label cost."""
from argparse import ArgumentParser
from collections import Counter
from datetime import datetime, timedelta, timezone
from time import perf_counter

from rank_job import BASE, HERE, POLICY, REPO, ROOT, open_pin, pin, read, save, sha
from rank_inventory import read_gzip

TOP_LEVEL = {"result.json", "config.json", "artifact.json", "curve.json", "plan.json"}


def walk_refs(obj):
    if isinstance(obj, dict):
        if {"path", "sha256", "bytes"} <= obj.keys():
            yield {k: obj[k] for k in ("path", "sha256", "bytes")}
        else:
            for value in obj.values():
                yield from walk_refs(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk_refs(value)


def job_line(file):
    data = read(file)
    summary = {k: data[k] for k in ("module", "args", "exit", "forced", "active_after", "cpu", "peak_mb")}
    assert summary["active_after"] == 0, file
    return dict(**summary, receipt=pin(file), wall_s=data["stop"]-data["start"],
                deadline_fired=bool(data.get("deadline_fired")), log=pin(file.parent.parent/data["log"]))


def label_cost(result):
    totals = Counter()
    rejects = Counter()
    for rec in result["records"]:
        item = read_gzip(rec["menu"])
        if rec["excluded"]:
            rejects["resource_or_illegal_menu"] += 1
        if rec["technical"]:
            rejects["technical_exception"] += 1
        if not rec["valid"]:
            rejects["masked_full_menu"] += 1
        for s in item["scenarios"]:
            mode = s["scenario"]["mode"]
            room = s["scenario"]["room"]
            for c in s["options"]:
                if "technical" in c:
                    rejects["technical_battle_prefix"] += 1
                    continue
                totals["full_labels"] += 1
                totals[f"{mode}/{room}"] += 1
                totals["negative_loss"] += int(c["L"] < 0)
                totals["deaths"] += c["death"]
                totals["short_proofs"] += c["short_verified"]
                for k in ("seconds", "native_s", "proof_s"):
                    totals[k] += c[k]
    reused = result.get("reused_menus", 0)
    return dict(totals=totals, excluded=dict(rejects), menu_count=result["menus"], valid=result["valid"],
                actual_valid=result["valid_actual"], wall_s=result["wall_s"],
                reused_menus=reused, full_labels_per_s=totals["full_labels"]/result["wall_s"] if not reused else None)


def seal(run_ids, primary):
    references = {}
    for result in (ROOT/f"{run}/result.json" for run in primary):
        open_pin(pin(result))
    windows = {}
    for stage in sorted(ROOT.iterdir()):
        if not stage.is_dir():
            continue
        windows[stage.name] = [job_line(j) for j in sorted((stage/"jobs").glob("*.json"))]
        assert windows[stage.name], f"No drained Job receipt in {stage}"
    reports = {}
    timing = {}
    for name in run_ids:
        run = ROOT/name
        files = sorted(p for p in run.iterdir() if p.name in TOP_LEVEL)
        reports[name] = [pin(p) for p in files]
        for path in files:
            data = read(path)
            for ref in (pin(path), *walk_refs(data)):
                prior = references.setdefault(ref["path"], ref)
                assert ref == prior, ref
        ending = run/"result.json"
        if ending.is_file():
            outcome = read(ending)
            if outcome.get("verification") == "FULL" and "records" in outcome and "conditions" in outcome:
                timing[name] = label_cost(outcome)
    planning = [pin(ROOT/"budget-plan.json")]
    if (ROOT/"budget-decision.json").is_file():
        planning.append(pin(ROOT/"budget-decision.json"))
    baseline_cost = ROOT/"legacy-bxl-timing.json"
    for ref in (*walk_refs(windows), pin(ROOT/"engineering-regression.json"), *planning,
                pin(baseline_cost), *walk_refs(read(baseline_cost))):
        assert references.setdefault(ref["path"], ref) == ref
    index = HERE/"external-index.json"
    save(index, [references[p] for p in sorted(references)])
    save(HERE/"archive.json", dict(base=BASE, policy=sha(POLICY),
         sealed=datetime.now(timezone(timedelta(hours=8))).isoformat(), primary=primary, runs=reports,
         all_windows=windows, native_timing=timing, regression=pin(ROOT/"engineering-regression.json"), planning=planning,
         legacy_bxl_timing=pin(baseline_cost),
         external_index=dict(file=index.name, sha256=sha(index), count=len(references)),
         frozen_model_refs=[r for r in references if "best-weights.pt" in r]))
    return len(references)


def verify():
    index = HERE/"external-index.json"
    archive = read(HERE/"archive.json")
    assert archive["policy"] == sha(POLICY) and archive["base"] == BASE
    assert archive["external_index"]["sha256"] == sha(index)
    entries = read(index)
    assert len(entries) == archive["external_index"]["count"]
    assert len({item["path"] for item in entries}) == len(entries)
    for n, ref in enumerate(entries, 1):
        open_pin(ref)
        if n%400 == 0:
            print("verified", n, len(entries), flush=True)
    assert (REPO/"docs/m1-rep-23-rank-0-results.md").is_file()
    return len(entries)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="*")
    parser.add_argument("--primary", nargs="+", default=[])
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    begin = perf_counter()
    if args.verify:
        assert not args.runs
        count = verify()
    else:
        assert args.primary
        runs = args.runs or [path.name for path in sorted(ROOT.iterdir()) if path.is_dir()]
        count = seal(runs, args.primary)
    print("archive", count, "seconds", round(perf_counter()-begin, 2), flush=True)


if __name__ == "__main__":
    main()
