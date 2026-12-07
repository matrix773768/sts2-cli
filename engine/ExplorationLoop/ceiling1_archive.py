"""Seal CEILING-1 receipts only after verifying every research process tree is drained."""
from datetime import datetime
from collections import Counter
import gzip
from hashlib import sha256
import json

from ceiling01_capture import dependencies
from ceiling02_archive import references
from ceiling02_pair import payload_hash
from ceiling02_paths import CEILING0, OUT, RAW, artifact, checked, pin, read, save


def audit_public_tape(row):
    from spire.proto import parse_frame
    from spire.schema import Table

    totals = Counter()
    for mode in ("jb", "sn"):
        def find(name):
            proof, = [a for a in row["assets"] if a["path"].endswith(f"/{mode}/{name}")]
            return checked(proof)[0]
        tape = read(find("receipt.private.json.gz"))
        extra = {r["after_action"]: r for r in tape["interface_steps"]}
        ordered = []
        for i, move in enumerate(tape["moves"]):
            ordered.append(move)
            if i in extra:
                ordered.append(extra[i])
        observations = find("observations.public.jsonl.gz")
        previous = -1
        with gzip.open(observations, "rt", encoding="utf8") as stream:
            for i, (line, move) in enumerate(zip(stream, ordered, strict=True)):
                item = json.loads(line)
                assert set(item) == {"frame", "decision", "previous", "row"}
                frame = parse_frame(bytes.fromhex(item["frame"]), verify_hashes=True)
                assert frame.hdraw is None and item["decision"] == i and item["previous"] == previous
                assert item["row"] == move["row"] and 0 <= item["row"] < len(frame.table(Table.ACTIONS))
                assert payload_hash(frame) == move["public"]
                if mode == "sn":
                    score = move["score"]
                    probabilities = dict(score["scores"])
                    assert score["row"] == item["row"] and probabilities[score["row"]] == max(probabilities.values())
                previous = item["row"]
                totals[mode] += 1
    return totals


def archive():
    if (OUT / "archive.json").exists():
        raise FileExistsError("Run already sealed")
    from guard import win

    job_paths = sorted((OUT / "jobs").glob("*.json"))
    jobs = [read(p) for p in job_paths]
    logs = {f.name for f in RAW.glob("ceiling*.log") if f.stem.rsplit("-", 1)[-1].isdigit()}
    assert logs == {r["log"] for r in jobs}, "unfinished work or missing worker receipts"
    assert all(row["active_after"] == 0 for row in jobs)
    survivors = [r["pid"] for r in jobs
                 if r.get("process_identity") and win.process_identity(r["pid"]) == r["process_identity"]]
    assert not survivors, survivors
    pins = {}
    def include(value):
        for ref in references(value):
            pins[ref["path"], ref["sha256"]] = ref

    for path in OUT.glob("*.json"):
        include(read(path))
    for name in ("build-collector-plating.json", "build-auditor-plating.json", "build-official.json", "build-c-host.json"):
        include(artifact(name))
    for name in ("weights-v2.2.json", "dependency-sources.json", "sn-model-v2.2.json", "sn-host-advisor9.json"):
        include(read(CEILING0 / name))
    dependencies()
    public = Counter()
    verified = 0
    for path in RAW.glob("formal/cohort-*/*/result.json"):
        row = read(path)
        include(row)
        include(pin(path))
        if row["independent_paired"]:
            public.update(audit_public_tape(row))
            verified += 1
    assert verified == read(OUT / "statistics.json")["verified"]
    for row in jobs:
        include(pin(RAW / row["log"]))
    for pin_record in pins.values():
        checked(pin_record)
    result = {"sealed_at": datetime.now().astimezone().isoformat(), "active_after": 0, "survivors": [],
              "jobs": len(jobs), "job_receipts": [{"path": p.name, "sha256": sha256(p.read_bytes()).hexdigest()} for p in job_paths],
              "failed_jobs": [{k:r[k] for k in ("module", "args", "exit", "log", "forced")} for r in jobs if r["exit"]],
              "verified_assets": len(pins), "verified_public_frames": public, "assets": list(pins.values())}
    save(OUT / "archive.json", result)
    print({k:v for k,v in result.items() if k not in {"assets", "job_receipts"}})


if __name__ == "__main__":
    archive()
