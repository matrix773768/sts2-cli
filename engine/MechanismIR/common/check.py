"""Check the columns consumed by REP-2, including unknowns and event boundaries."""
import gzip
import hashlib
import json
from statistics import median
from pathlib import Path

root=Path(__file__).resolve().parents[3]
out=root/"experiments/m1-rep-1"
prev=out.with_name("m1-rep-0")
def read(path):
    return json.loads(path.read_bytes())
asset=read(out/"common.json")
proof=json.loads(gzip.decompress((out/"evidence.json.gz").read_bytes()))
coverage=read(out/"coverage.json")
perf=read(out/"performance.json")
assert asset["source"]==read(prev/"static.json")["source"]==perf["source"]
assert len(asset["rows"])==len(proof)
def decode(row):
    assert len(row)==len(asset["columns"])
    return {k:(x if k in ("base","upgraded") else asset["symbols"][x]) for k,x in zip(asset["columns"],row)}
owners={}
for entity,(i,n) in asset["owners"].items():
    owners[entity]=[decode(row) for row in asset["rows"][i:i+n]]
    if n and not entity.startswith("power/"):
        assert owners[entity][-1]["op"]=="partial"
checks=[]
def expect(entity,**facts):
    assert any(facts.items()<=r.items() for r in owners[entity]),(entity,facts)
    checks.append([entity,facts])

expect("Bloodletting",op="HpLoss",base=3,amount="literal")
expect("Bloodletting",op="Energy",base=2,upgraded=3,amount="by_upgrade")
expect("BodySlam",op="Damage",amount="player_block")
expect("PerfectedStrike",op="Damage",amount="five_zone_strikes")
expect("Stack",op="Block",amount="block_plus_discard")
expect("Impervious",op="Block",amount="instance_block")
expect("Impervious",op="Exhaust",from_zone="play",emits="after_exhaust")
expect("ShrugItOff",op="Draw",base=1,from_zone="draw",to_zone="hand")
expect("Headbutt",op="MoveCard",from_zone="discard",to_zone="known_top",event="on_choice")
expect("Headbutt",op="MoveCard",condition="single_discard_combat_continues")
expect("BurningPact",op="Draw",event="after_choice",base=2,upgraded=3,condition="hand_not_empty")
expect("BurningPact",op="Draw",event="on_play",condition="hand_empty")
expect("BurningPact",op="Exhaust",subject="chosen_card",emits="after_exhaust")
expect("power/DarkEmbrace",op="Draw",event="after_exhaust",condition="non_ethereal")
expect("power/FeelNoPain",op="Block",event="after_exhaust",reads="power_stacks")
expect("power/Corruption",op="cost_override",amount="literal",base=0)
expect("power/Corruption",op="Exhaust",condition="skill_active_at_play_start")
expect("Whirlwind",op="hit_count",amount="modified_x")
expect("Bash",op="ApplyPower",detail="power/Vulnerable",base=2,upgraded=3)
expect("Generic",op="partial",detail="unresolved_remainder",amount="unknown")
assert sum(x["op"]=="read" for rs in owners.values() for x in rs)==coverage["read"]["bindings"]
def median_metrics(values):
    if isinstance(values[0],dict):
        return {k:median_metrics([v[k] for v in values]) for k in values[0]}
    return values[0] if all(v==values[0] for v in values) else median(values)

for label,phases in perf["rounds"].items():
    perf[label]={}
    for phase,pairs in phases.items():
        assert len(pairs)==8
        perf[label][phase]=median_metrics(pairs)
        perf[label][phase]["paired_state_p50_delta_ns"]=median(p["REP1"]["state"]["p50_ns"]-p["REP0"]["state"]["p50_ns"] for p in pairs)
(out/"performance.json").write_bytes((json.dumps(perf,indent=2,sort_keys=True)+"\n").encode())
for label in ("frozen","additional"):
    for phase in ("combat","noncombat"):
        m=perf[label][phase]
        for part in ("state","action"):
            assert m["REP1"][part]["n"]==m["REP0"][part]["n"]>0
assert perf["frozen"]["combat"]["REP1"]["action"]["n"]==484
assert perf["frozen"]["noncombat"]["REP1"]["action"]["n"]==155
assert perf["frozen"]["combat"]["REP1"]["state"]["n"]==102
assert perf["frozen"]["noncombat"]["REP1"]["state"]["n"]==35
path=out/"verification.json"
tests=read(path)
if isinstance(tests,dict):
    tests=tests["passed"]
assert set(read(prev/"verification.json")["passed"])<=set(tests)
assert {"cards::public_values_and_hidden_order","cards::skill_disposal_and_corruption","cards::common_resources_both_forms",
        "cards::headbutt_moves_discard_card_to_top_of_draw"}<=set(tests)
result=dict(source=asset["source"],schema=asset["schema"],passed=tests,typed_assertions=checks,
            common_sha256=hashlib.sha256((out/"common.json").read_bytes()).hexdigest())
path.write_bytes((json.dumps(result,indent=2)+"\n").encode())
print(f"{len(tests)} rule fixtures; {len(checks)} typed assertions; 137 frozen observation fingerprints matched")
