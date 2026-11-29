"""Check frozen panel physical identities and outcome replay. Never supplies hashes to the policy."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

exe, evidence = map(Path, sys.argv[1:3])
freeze = json.loads((evidence/"freeze.json").read_text())
worlds, receipts = [], []
start = time.monotonic()
with tempfile.TemporaryDirectory() as tmp:
    for name, mode, update in [("initial","greedy",0),("final","greedy",freeze["update"]),("lightweight","light",0)]:
        prefix = Path(tmp)/name
        raw = subprocess.check_output([exe,mode,evidence/f"w{update}.f32",prefix,str(freeze["seed"]),
                                      str(freeze["donors"]),str(freeze["limit"]),str(freeze["root_shuffle"]),"0"])
        rows = list(map(json.loads, prefix.with_suffix(".jsonl").read_text().splitlines()))
        keys = [r.pop("world_audit") for r in rows]
        if not worlds:
            worlds = keys
        assert worlds == keys and len(set(keys)) == len(keys) == freeze["limit"]
        with gzip.open(evidence/f"{name}.jsonl.gz","rt") as f:
            for actual,expected in zip(rows,map(json.loads,f),strict=True):
                expected.pop("world_audit",None)
                assert actual == expected, (name,actual,expected)
        receipts.append(json.loads(raw.decode().splitlines()[-1])["wall_s"])
(evidence/"world-audit.json").write_text(json.dumps(dict(roots=len(worlds),exact_record_replays=3*len(worlds),
    ordered_hash_sha256=hashlib.sha256(json.dumps(worlds).encode()).hexdigest(),worker_s=receipts,wall_s=time.monotonic()-start),indent=1))
