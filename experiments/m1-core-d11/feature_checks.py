"""Public-feature witnesses on independent rules, including relabeling real edges."""
import copy
import numpy as np
from common import *
sys.path.insert(0,str(MECH))
from encoder import encode
from verify_rules import witness

def main():
    c=read(E/"catalog.gz")["entries"]
    raw=c["SLUDGE_SPINNER_WEAK"];other=copy.deepcopy(raw)
    for g,table in enumerate(raw["graphs"]):
        ren={k:f"anon{len(table)-i}" for i,k in enumerate(sorted(table))}
        restored={}
        for k,v in table.items():
            row=copy.deepcopy(v)
            if row.get("next"):row["next"]=ren[row["next"]]
            for b in row.get("branches",[]):b["to"]=ren[b["to"]]
            restored[ren[k]]=row
        other["graphs"][g]=restored
        for world in other["worlds"]:
            for s in world:
                if s["graph"]==g:
                    s.update(species="unlabeled",opening=ren[s["opening"]],initial=ren[s["initial"]])
    diff=float(np.max(np.abs(encode(raw)-encode(other))));assert diff<1e-5
    paired=witness([2],[0],[["Reattach",25]]);paired["worlds"][0]*=2
    no_link=copy.deepcopy(paired);no_link["worlds"][0][1]=no_link["worlds"][0][1]|dict(powers=[])
    assert not np.allclose(encode(paired),encode(no_link))
    weighted=copy.deepcopy(raw)
    for t in weighted["graphs"]:t["RAND"]["branches"][0]["weight"]*=2
    assert not np.allclose(encode(raw),encode(weighted))
    save(E/"feature-checks.json",dict(anonymous_permutation_max_abs=diff,same_roster_size_link_detected=True,
         stochastic_branch_weight_detected=True))
if __name__=="__main__":main()
