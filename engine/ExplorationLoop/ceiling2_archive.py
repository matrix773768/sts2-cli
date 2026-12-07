"""Close CEILING-2 by checking immutable evidence and all drained worker trees."""
from collections import Counter
from datetime import datetime
import gzip
from hashlib import sha256
import json

from ceiling01_capture import dependencies
from ceiling02_archive import references
from ceiling02_pair import payload_hash
from ceiling02_paths import CEILING0, OUT, RAW, artifact, checked, pin, read, save
from ceiling1_archive import audit_public_tape
from ceiling2_stats import main_pairs


def audit_source_public(source):
    from spire.proto import parse_frame
    from spire.schema import Table

    run = read(checked(source["tape"])[0])
    choice, = [r for r in source["assets"] if r["path"].endswith("/sn/observations.public.jsonl.gz")]
    count = 0
    prior = -1
    with gzip.open(checked(choice)[0],"rt",encoding="utf8") as stream:
        for i,(step,line) in enumerate(zip(run["steps"],stream,strict=True)):
            entry = json.loads(line)
            assert set(entry) == {"decision","previous","row","frame"}
            frame = parse_frame(bytes.fromhex(entry["frame"]),verify_hashes=True)
            assert frame.hdraw is None and entry["decision"]==i and entry["previous"]==prior
            assert entry["row"]==step["row"] and 0<=entry["row"]<len(frame.table(Table.ACTIONS))
            assert payload_hash(frame)==step["public"]
            scores = dict(step["scores"]["scores"])
            assert scores[entry["row"]]==max(scores.values())
            prior = entry["row"]
            count += 1
    return count


def archive():
    if (OUT/"archive.json").exists():
        raise FileExistsError("Already sealed")
    from guard import win

    files = sorted((OUT/"jobs").glob("*.json"))
    receipts = [read(path) for path in files]
    logs = {p.name for p in RAW.glob("ceiling*.log") if p.stem.rsplit("-",1)[-1].isdigit()}
    assert logs == {r["log"] for r in receipts}, "A supervision receipt is missing or a study job is still running"
    assert all(r["active_after"]==0 for r in receipts)
    survivors = [r["pid"] for r in receipts if r.get("process_identity") and win.process_identity(r["pid"])==r["process_identity"]]
    assert not survivors
    fingerprints = {}
    def add(obj):
        for ref in references(obj):
            fingerprints[ref["path"],ref["sha256"]] = ref
    for path in sorted(OUT.glob("*.json")):
        add(read(path))
    for name in ("build-collector-plating.json","build-auditor-plating.json","build-official.json","build-c-host.json"):
        add(artifact(name))
    for name in ("weights-v2.2.json","sn-model-v2.2.json","dependency-sources.json","sn-host-advisor9.json"):
        add(read(CEILING0/name))
    for row in receipts:
        add(pin(RAW/row["log"]))
    panel = read(OUT/"panel.json")
    rows = main_pairs(panel)
    dependencies()
    sourceFrames = sum(audit_source_public(source) for source in read(OUT/"sn-formal.json")["results"] if source["cold_verified"])
    combatFrames = Counter()
    for r in rows:
        if r["receipt"]:
            add(r["receipt"])
        if r["paired"]:
            combatFrames.update(audit_public_tape(r["receipt"]["result"]))
    for ref in fingerprints.values():
        checked(ref)
    study = {"sealed_at":datetime.now().astimezone().isoformat(),"jobs":len(receipts),"survivors":survivors,
             "active_after":0,"assets_checked":len(fingerprints),"sn_source_public_frames":sourceFrames,
             "boss_public_frames":combatFrames,
             "job_receipts":[{"name":p.name,"sha256":sha256(p.read_bytes()).hexdigest()} for p in files],
             "failed_jobs":[{k:r[k] for k in ("module","args","exit","log","forced")} for r in receipts if r["exit"]],
             "assets":list(fingerprints.values())}
    save(OUT/"archive.json",study)
    print({k:v for k,v in study.items() if k not in {"assets","job_receipts"}})


if __name__=="__main__":
    archive()
