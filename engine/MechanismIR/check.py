"""Fail if runtime witnesses, lowered rules, or online references drift apart."""
import gzip
import json
from pathlib import Path

d=Path(__file__).resolve().parents[2]/"experiments/m1-rep-0"
def read(name):
    raw=(d/name).read_bytes()
    return json.loads(gzip.decompress(raw) if name.endswith(".gz") else raw)
catalog=read("catalog.json")
coverage=read("coverage.json")
ir=read("mechanisms.json.gz")
samples=read("examples.json.gz")["entities"]
table=read("static.json")
bench=read("performance.json")
assert all(x["source"]==catalog["source"] for x in (coverage,ir,table,bench,read("rules.json.gz"),read("sources.json.gz")))
assert len(table["cards"])==len(catalog["cards"])==coverage["universe"]
assert len({x[0] for x in table["cards"].values()})==len(table["cards"])
for owner,entity in ir["entities"].items():
    for rule in entity["rules"]:
        assert rule["owner"]==owner and rule["event"]["kind"] and rule["phase"]
        for i,e in enumerate(rule["effects"]):
            assert i==e["order"] and len(e["source"])==3
            if e["op"]=="OpaqueEffect":
                assert {"reason","known_reads","known_writes","impact"} <= e["unresolved"].keys()
    if owner.startswith("Card/"):
        effects=entity["rules"][0]["effects"]
        mask=sum(1<<i for i,x in enumerate(table["operators"]) if any(n["op"]==x for n in effects))
        assert table["cards"][owner[5:]][1:3]==[mask,1]
def ops(key):
    return [x["operator"] for x in samples[key]["handler"]["nodes"] if "operator" in x]
assert ops("Feed")==["Damage","GainMaxHP"]
assert ops("Anger")==["Damage","CreateCard"]
assert ops("Offering")==["Energy","Draw"]
assert ops("SwordBoomerang")==["RandomChoice","Damage"]
assert ops("BurningPact")==["Draw","PlayerChoice"]
assert any("else state . player . hand . is_empty" in str(n["scope"]) for n in samples["BurningPact"]["handler"]["nodes"] if n.get("operator")=="PlayerChoice")
assert any("state . player . block" in f["rust_body"] for f in samples["BodySlam"]["dependencies"])
assert any("CardTag :: Strike" in f["rust_body"] and "player . exhaust" in f["rust_body"] for f in samples["PerfectedStrike"]["dependencies"])
assert ir["entities"]["Card/BurningPact"]["rules"][1]["event"]["kind"]=="PostChoiceEffect::DrawCards"
assert ir["entities"]["Relic/StrikeDummy"]["rules"][0]["phase"]=="modify_additive"
assert len(ir["entities"]["Relic/Kunai"]["rules"])==3
cards=catalog["cards"]
assert [v["damage"] for v in cards["StrikeIronclad"]["forms"]]==[6,9]
assert cards["AscendersBane"]["forms"][1] is None and not cards["AscendersBane"]["forms"][0]["playable_keyword_gate"]
assert cards["Salvo"]["forms"][0]["damage"]==10
assert cards["Generic"]["forms"]==[None,None]
tests=read("verification.json")
if isinstance(tests,dict):
    tests=tests["passed"]
assert len(set(tests))==len(tests) and {"cards::feed_boundaries","powers::corruption_zeroes_skill_cost","relics::kunai_third_attack_grants_dexterity"}<=set(tests)
(d/"verification.json").write_text(json.dumps(dict(schema="rep/0.1",source=catalog["source"],rules=catalog["rules"],passed=tests,
    static_checks="check.py",scope="Selected concrete executions and artifact assertions"),sort_keys=True,indent=2)+"\n",encoding="utf8")
print(f"{len(tests)} Rust witnesses; {len(ir['entities'])} IR entities checked")
