"""Verify bounded evidence against full small trees and all accepted physical prefixes."""
import json
from collections import Counter
from pathlib import Path
from labels import reduce_tree, BUDGETS, DEPTHS

def jobs(roots):
    check = [dict(r["job"], verify=True, perturb=True) for r in roots]
    small = [r for r in roots[:512] if 12 <= r["used"] < 450 and
             sum(e[1]=="ok" for e in r["edges"]) >= 8][:12]
    return check + [dict(r["job"],budget=20000,reverse=True,verify=True) for r in small]

def verify(roots,proof):
    assert len(proof)==len(jobs(roots))
    report=Counter()
    for a,b in zip(roots,proof):
        for k in ("edges","menu","root","ordinary","prefix","board","prescribed"):
            assert a.get(k)==b.get(k),(a["job"]["id"],k)
        assert b["replayed"]==sum(e[2] is not None for e in b["edges"])
        report["replayed_prefixes"]+=b["replayed"]
        report["perturbed_roots"]+=1
    by_id={r["job"]["id"]:r for r in roots}
    for ref in proof[len(roots):]:
        a=by_id[ref["job"]["id"]]
        assert ref["used"]<20000
        def paths(r):return {tuple(e[0]):e[1:5]+e[6:] for e in r["edges"]}
        assert paths(a)==paths(ref)
        rr,_,_=reduce_tree(ref,20000)
        for budget in BUDGETS:
            low,_,_=reduce_tree(a,budget)
            for x,y in zip(low,rr):
                for d in DEPTHS:
                    for lhs,rhs in zip(x["levels"][d]["values"],y["levels"][d]["values"]):
                        for k,(ev,v,_) in lhs.items():
                            other,w,_=rhs[k]
                            if ev=="upper":assert v>=w
                            elif ev=="lower":assert v<=w
                            else:assert v==w and ev==other
                            report["checked_"+ev]+=1
        report["exhaustive_roots"]+=1
    return report
