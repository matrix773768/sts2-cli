"""Verify fixed-panel identities, archived external bytes, and Windows worker recovery."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json

from ceiling02_archive import references, statistics
from ceiling02_paths import OUT, PREVIOUS, RAW, artifact, checked, pin, read, save


def battle_tapes(record, mode):
    receipt, = [a for a in record["assets"] if a["path"].endswith(f"/{mode}/receipt.private.json.gz")]
    return read(checked(receipt)[0])


def same_prior_actions(old, new):
    results = []
    for mode in ("jb", "sn"):
        before, after = (battle_tapes(row, mode) for row in (old, new))
        action = lambda run: [(r["native"], r["row"], r["public"]) for r in run["moves"]]
        results.append(action(before) == action(after) and before["terminal"] == after["terminal"])
    return all(results)


def run():
    if (OUT / "archive.json").exists():
        raise FileExistsError("This run has been sealed")
    pinned = {}

    def include(value):
        for ref in references(value):
            pinned[ref["path"], ref["sha256"]] = ref

    for file in OUT.glob("*.json"):
        include(read(file))
    for name in ("production.json", "build-auditor.json", "build-c-host.json", "build-official.json"):
        include(artifact(name))
    prior = read(PREVIOUS / "pair-24.json")
    for result in prior["results"]:
        if not result["independent_paired"]:
            include(result["assets"])
    for p in RAW.glob("paired/*/summary.json"):
        include(read(p))
        include(pin(p))
    for p in RAW.glob("paired/*/*/result.json"):
        include(read(p))
    for p in RAW.glob("branches/*/summary.json"):
        include(read(p))
        include(pin(p))
    from guard import win
    jobs = sorted((OUT / "jobs").glob("*.json"))
    logs = {f.name for f in RAW.glob("ceiling*.log") if f.stem.rsplit("-", 1)[-1].isdigit()}
    children = [read(p) for p in jobs]
    if logs != {row["log"] for row in children}:
        raise RuntimeError(f"Research Jobs are pending or missing a receipt: {sorted(logs - {r['log'] for r in children})}")
    assert all(row["active_after"] == 0 for row in children)
    survivors = [row["pid"] for row in children if row.get("process_identity") and win.process_identity(row["pid"]) == row["process_identity"]]
    assert not survivors, survivors
    for row in children:
        include(pin(RAW / row["log"]))
    for ref in pinned.values():
        checked(ref)
    fixed = read(OUT / "pair-fixed.json")
    plan = read(OUT / "pilot-plan.json")
    assert [r["id"] for r in fixed["results"]] == plan["phase1"] + plan["phase2"]
    older = {row["id"]: row for row in prior["results"]}
    regression = [{"id": r["id"], "encounter": r["encounter"], "confirmed": r["independent_paired"],
                   "public_and_action_tapes_equal": r["independent_paired"] and same_prior_actions(older[r["id"]], r)}
                  for r in fixed["results"] if older[r["id"]]["independent_paired"]]
    fresh_path = OUT / "pair-fresh.json"
    fresh = read(fresh_path)["results"] if fresh_path.exists() else []
    archive = {"sealed": datetime.now().astimezone().isoformat(), "assets": list(pinned.values()),
               "fixed_by_category": Counter(r["category"] for r in fixed["results"] if r["independent_paired"]),
               "fixed_statistics": statistics(fixed["results"]), "fresh_statistics": statistics(fresh),
               "regression": regression, "jobs": len(children), "active_after": 0, "survivors": survivors,
               "job_receipts": [{"name": p.name, "sha256": sha256(p.read_bytes()).hexdigest()} for p in jobs],
               "failed_jobs": [{key: row[key] for key in ("module", "args", "exit", "log", "forced")}
                               for row in children if row["exit"] != 0]}
    save(OUT / "archive.json", archive)
    print(json.dumps({k:v for k,v in archive.items() if k not in {"assets", "job_receipts", "regression"}}, ensure_ascii=False))


if __name__ == "__main__":
    run()
