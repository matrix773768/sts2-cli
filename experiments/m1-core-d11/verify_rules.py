from collections import Counter
import copy
import numpy as np
from common import *
sys.path.insert(0,str(MECH))
from encoder import encode,propagate,template,POWER,MOVES,node_values

def witness(damage,edges,power=None):
    graph={str(i):dict(type="move",intents=[f"Attack {{ damage: {v} }}"],once=False,next=str(edges[i])) for i,v in enumerate(damage)}
    return dict(graphs=[graph],worlds=[[dict(species="fixture",graph=0,opening="0",hp=50,block=0,counter=0,powers=power or [])]])
def main():
    cat=read(E/"catalog.gz")["entries"];cov=Counter();powers=Counter();variants={}
    for enc,row in cat.items():
        entities={(e["species"],e["graph"]) for w in row["worlds"] for e in w}
        variants[enc]=len({tuple((e["species"],e["opening"]) for e in w) for w in row["worlds"]})
        for kind,g in entities:
            for src in template(kind,row["graphs"][g]).values():
                cov[src["type"]]+=1
                if src["type"]=="move":
                    cov[src["callback_coverage"]]+=1
                if src["type"]=="condition":
                    cov["predicate_unknown" if "callback" not in src else "predicate_audited"]+=1
        for w in row["worlds"]:
            for e in w:
                for k,n in e["powers"]:powers[k]+=1
        assert np.isfinite(encode(row)).all()
    x=witness([2,8,4],[1,2,0]);same=copy.deepcopy(x)
    same["worlds"][0][0].update(species="anonymous",opening="other0")
    same["graphs"][0]={"other"+k:v|dict(next="other"+v["next"]) for k,v in x["graphs"][0].items()}
    assert np.allclose(encode(x),encode(same))
    for changed in [witness([8,2,4],[1,2,0]),witness([2,8,4],[2,0,1]),
                    witness([2,8,4],[1,2,0],[["Ritual",2]]),witness([2,8,4],[1,2,0],[["Reattach",25]])]:
        assert not np.allclose(encode(x),encode(changed))
    assert not np.allclose(encode(witness([2],[0],[["Ritual",2]])),encode(witness([2],[0],[["Ritual",4]])))
    clam=cat["SEWER_CLAM_NORMAL"]
    assert {w[0]["hp"] for w in clam["worlds"]}=={56}
    assert all(["Plating",8] in w[0]["powers"] for w in clam["worlds"])
    assert all(w[0]["hp"]==55 for w in cat["PUNCH_CONSTRUCT_NORMAL"]["worlds"])
    assert {w[0]["hp"] for w in cat["SEAPUNK_WEAK"]["worlds"]}=={44,45,46}
    assert all(["Reattach",25] in e["powers"] for e in cat["DECIMILLIPEDE_ELITE"]["worlds"][0])
    assert "TOXIC_MOVE" in cat["MYTES_NORMAL"]["graphs"][0] and MOVES["Myte","TOXIC_MOVE"][-1]==2
    save(E/"mechanism-coverage.json",dict(schema="v0.113.0.1",node_occurrences=cov,power_observations=powers,
        unknown_power_kinds=sorted(set(powers)-POWER.keys()),initial_lineup_phase_patterns=variants,
        anonymous_relabel=True,distinct_timing_topology_growth_and_link_trigger=True,
        spawn_hp_checked=["SewerClam","PunchConstruct","Seapunk"],encoder_hash=digest(MECH/"encoder.py")))
if __name__=="__main__":main()
