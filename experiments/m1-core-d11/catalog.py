"""Freeze a public population law independently of all combat and screening seeds."""
from collections import Counter
import re
import subprocess
import time
from common import *

def main():
    t=time.perf_counter();exe=BUILD/"target/release/enemy_export.exe";reg=registry()
    old=read(HERE.parent/"m1-core2/catalog.json.gz");catalog={};audit={}
    for enc in A+B+C:
        act,variant=reg[enc]
        row=json.loads(subprocess.check_output([exe,enc,variant,"128"]))
        row.update(act=act,variant=variant)
        catalog[enc]=row
        for world in row["worlds"]:
            for e in world:
                nodes=row["graphs"][e["graph"]];assert e["opening"] in nodes and e["hp"]>0
                for node in nodes.values():
                    if node["type"]=="move":assert not node["next"] or node["next"] in nodes
                    else:assert all(b["to"] in nodes for b in node["branches"])
                if e["species"] not in audit:
                    hist=old["graphs"].get(previous.name(e["species"]),[])
                    audit[e["species"]]=dict(nodes=len(nodes),historical_nodes=len(hist),
                          matched_names=len(set(nodes)&{x["MoveId"] for x in hist}))
    species=lambda encs:{e["species"] for k in encs for w in catalog[k]["worlds"] for e in w}
    assert species(B)<=species(A) and not species(C)&species(A+B)
    def graph(enc):return catalog[enc]["graphs"][0]
    spin=graph("SLUDGE_SPINNER_WEAK")
    assert {b["repeat"] for b in spin["RAND"]["branches"]}=={"CannotRepeat"}
    assert all(b["weight"]==1 for b in spin["RAND"]["branches"])
    assert graph("SEWER_CLAM_NORMAL")["JET"]["next"]=="PRESSURIZE"
    kd=graph("KNOWLEDGE_DEMON_BOSS")
    assert kd["CURSE_CHECK"]["branches"][0]["predicate"]=="counter"
    assert any("hits: 3" in i for i in kd["KNOWLEDGE_OVERWHELMING"]["intents"])
    assert "Heal" in kd["PONDER"]["intents"]
    gar=catalog["PHANTASMAL_GARDENERS_ELITE"]["worlds"][0]
    assert len({e["opening"] for e in gar})==4 and all(any(k=="Skittish" for k,n in e["powers"]) for e in gar)
    save(E/"catalog.gz",dict(version="enemy-rules-v0.113.0.1",infra=PIN,seed="D11SPAWN{encounter}{i}",worlds=128,entries=catalog))
    save(E/"rule-audit.json",dict(seconds=time.perf_counter()-t,species={d:sorted(species(ks)) for d,ks in DOMAINS.items()},
        historical_comparison=audit,content_hashes={p.name:digest(p) for p in (BUILD/"crates/sts2-content/src/monsters").glob("act*.rs")},
        exporter=digest(exe),spawn_frequency_max_se=(.25/128)**.5))
if __name__=="__main__":main()
