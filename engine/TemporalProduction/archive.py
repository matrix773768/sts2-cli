"""Finalize the committed shards, proof index, report inputs and recovery ledger."""
from collections import Counter
from datetime import datetime
import importlib.util
import time

from audit_data import audit
from prod_paths import ASSET, FAST, HERE, OUT, PINS, RAW, checked, pin, read, sha, write
_spec = importlib.util.spec_from_file_location("temp2a_producer", HERE / "produce.py")
_producer = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_producer)


def recover_unindexed():
    """Fold durable verified receipts from an interrupted worker wave into the index."""
    contract = read(OUT / "formal-contract.json")
    formal = _producer.Progress("formal", contract["identity"], _producer.TARGET)
    pending = []
    root = RAW / "shards"
    for part in sorted(root.iterdir(), key=lambda p:(0 if p.name=="pilot" else 1 if p.name=="legacy" else 2,p.name)):
        if part.name not in ("pilot","legacy") and not part.name.startswith("fresh-"):
            continue
        layer = part / "commits"
        if not layer.is_dir():
            continue
        for receipt in sorted(layer.glob("*.json")):
            relative = receipt.relative_to(ASSET).as_posix()
            if relative not in formal.completed:
                info = read(receipt)
                assert info["identity"] == contract["identity"]
                for ref in info["proofs"].values():
                    checked(ref)
                pending.append(receipt)
    if pending:
        formal.add(pending,0,0,"recovered-atomic-receipts")
    return len(pending)


def fence_check():
    """Validate the exact weights used by the frozen runtime and its two proof binaries."""
    from pipeline import p
    info = read(OUT / "production-identity.json")
    assert p.PIN["old_value"] == info["old_C"]
    assert sha(p.native.W / "capacity.bin") == PINS["combat"]["sha256"]
    source_ref = next(x for x in read(FAST/"archive.json")["pins"]
                      if x["path"] == p.AUDIT.relative_to(ASSET).as_posix())
    assert p.AUDIT == checked(source_ref)
    return dict(old_C=info["old_C"], actor=pin(p.native.W / "capacity.bin"),
                actor_meta=pin(p.native.W / "capacity.json"), source_proof=pin(p.AUDIT),
                production_collector=info["compact"]["binary"], route_proof=pin(checked(PINS["greedy"])))


def run():
    t = time.perf_counter()
    recovered = recover_unindexed()
    stats = audit("formal", True)
    write(OUT/"formal-checkpoint.json.gz", read(OUT/"formal-progress.json"), sync=True)
    work = {}
    failed = []
    for path in sorted((OUT / "jobs").glob("*.json")):
        j = read(path)
        assert j["active_after"] == 0
        total = work.setdefault(j["module"], dict(jobs=0,cpu_s=0,wall_s=0,peak_mb=0,forced=0))
        total["jobs"] += 1
        total["cpu_s"] += j["cpu"]
        total["wall_s"] += j["stop"] - j["start"]
        total["peak_mb"] = max(total["peak_mb"],j["peak_mb"])
        total["forced"] += int(j["forced"])
        if j["exit"]:
            failed.append(dict(receipt=path.name, exit=j["exit"], forced=j["forced"]))
    files = sorted(p for p in OUT.iterdir() if p.is_file() and p.name not in ("archive.json","formal-progress.json")
                   and not p.name.endswith(".partial"))
    fingerprint = {p.name:sha(p) for p in files}
    external_failed = []
    for file in sorted(RAW.glob("failure*")):
        if file.is_file():
            external_failed.append(pin(file))
    receipts = {p.name:sha(p) for p in sorted((OUT/"jobs").glob("*.json"))}
    manifest = dict(formal=stats["accepted"], verified_groups=sum(stats["accepted"].values()),
                    state=stats["identity"], files=fingerprint, started=read(OUT/"budget.json"),
                    formal_progress=sha(OUT/"formal-progress.json"), deadline_recovered_shards=recovered,
                    jobs=work, job_receipts=receipts, active_workers_after_production=0,
                    failed_jobs=failed, external_failures=external_failed,
                    effective_policy=fence_check(), code={p.name:sha(p) for p in HERE.glob("*.py")},
                    audit_wall=time.perf_counter()-t, archived_at=datetime.now().astimezone().isoformat())
    write(OUT / "archive.json",manifest,sync=True)
    print("Archive",manifest["verified_groups"],"groups; recovered",recovered,
          "work",work,"wall",manifest["audit_wall"],flush=True)


if __name__ == "__main__":
    run()
