"""Compare archived A proofs against the current FULL evidence for matching cases."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from stability_entry import ROOT, open_pin, output, pin, read, save
from bench import digest, p


def reconcile(task):
    menu, current = task
    historical = {}
    for reference in menu["refs"]:
        proof_ref = reference["proof"]
        for row in read(open_pin(proof_ref)):
            key = row["accepted"]
            if key is None:
                continue
            matches = [trial for trial in row["attempts"] if trial["scenario"]["key"] == key]
            trial, = matches
            assert key not in historical
            historical[key] = (trial, proof_ref)

    findings = []
    for case in menu["group"]:
        key = case["scenario"]["key"]
        trial, source = historical[key]
        proof = trial["options"][case["option"]]
        assert trial["scenario"] == case["scenario"] and proof["verified"] and not proof["invalid"]
        original = digest(proof)
        if original != current[case["id"]]["digest"]:
            findings.append(dict(id=case["id"], menu=menu["id"], condition=key, option=case["option"],
                                 history=source, history_digest=original, current=current[case["id"]]))
    return len(menu["group"]), findings


def current_evidence(run, expected):
    rows = {}
    for lane in sorted(run.glob("lane-*.jsonl")):
        with lane.open("rb") as file:
            for line in file:
                row = p.orjson.loads(line)
                if row["phase"] == 0:
                    assert row["id"] not in rows
                    rows[row["id"]] = dict(digest=row["digest"], proof=row["file"])
    assert len(rows) == expected
    return rows


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--workers", type=int, default=4)
    args = cli.parse_args()
    assert 1 <= args.workers <= 6
    results = {}
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=get_context("spawn")) as pool:
        for run_name in ("sustained", "extension"):
            run = ROOT/run_name
            receipt = read(run/"result.json")
            panel = read(open_pin(receipt["panel"]))
            rows = current_evidence(run, receipt["expected"])
            tasks = [(menu, {case["id"]: rows[case["id"]] for case in menu["group"]})
                     for menu in panel["menus"]]
            counts, findings = 0, []
            for count, differences in pool.map(reconcile, tasks):
                counts += count
                findings.extend(differences)
            assert counts == receipt["expected"]
            results[run_name] = dict(compared=counts, mismatches=findings, result=pin(run/"result.json"))
            save(output()/"comparison.json", results)
            print(f"{run_name}: {counts} historical FULL comparisons, {len(findings)} semantic differences", flush=True)
    if any(result["mismatches"] for result in results.values()):
        raise RuntimeError("historical FULL semantic differences; see comparison.json")


if __name__ == "__main__":
    main()
