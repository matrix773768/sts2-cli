"""Verify the small committed receipts independently of the local engine installation."""
from pathlib import Path
import collections
import gzip
import hashlib
import json

base=Path(__file__).resolve().parent
e=base/"evidence"
load=lambda p:json.loads(p.read_bytes())
ledger=load(e/"ledger.json")
for p,expected in ledger["source_sha256"].items():
    assert hashlib.sha256((base/p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()==expected,p
runs=json.load(gzip.open(e/"attempts.json.gz","rt",encoding="utf8"))
summary={(r["mode"],r["w"]):r for r in load(e/"summary.json")}
assert len(runs)==len(summary)==18
for batch in runs:
    r=summary[batch["mode"],batch["workers"]]
    rows=batch["runs"]
    assert [x["seed"] for x in rows]==list(range(1000,1128))
    assert collections.Counter(x["reason"] for x in rows)==r["run_outcomes"]
    assert not r["trajectory_mismatches"]
    assert sum(b["trace_bytes"] for b in batch["processes"])==r["bytes"]
    fights=[f for x in rows for f in x["battles"]]
    ends=collections.Counter(f["reason"] for f in fights)
    assert ends==r["natural_outcomes"]
    assert r["valid_units"]==(ends["lost"]+ends["survived"] if fights else sum(x["reason"] in ("lost","won") for x in rows))
    assert all(x["hp"]<=0 for x in rows if x["reason"]=="lost")
d=load(e/"diagnostic.json")["runs"][0]
assert d["act"]==3 and d["reason"]=="lost"
fixture=next(x for x in d["checks"] if x.get("fixture")=="fixed-ten-v1")
assert fixture["resolved_prompt_actions"]>0 and fixture["permutations"][0]!=fixture["permutations"][1]
for action,unresolved,den,children in fixture["legal_edges"]:
    assert sum(x[0] for x in children)+unresolved==den
alloc=load(e/"allocation.json")["runs"][0]
assert len([c for c in alloc["checks"] if c.get("paired_search_seeds")==16 and c["alloc_count_bytes"]["combat"][0]>0])==3
assert load(e/"frontier.json")["all_physical"]==5400
with gzip.open(e/"late-public-trace.jsonl.gz","rt",encoding="utf8") as f:
    trace=list(map(json.loads,f))
assert trace[-1][:3]==[1011,"terminal","lost"]
assert sum(isinstance(x[1],int) and isinstance(x[2],int) for x in trace)==d["steps"]
print("18 capacity arms, 2304 donor/run attempts, all receipts and migration fixtures verified")
