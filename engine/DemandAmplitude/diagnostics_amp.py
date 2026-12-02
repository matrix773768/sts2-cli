"""Outcome failure accounting and strict threshold support in existing historical witnesses."""
from collections import Counter,defaultdict
from amplitude import *
from select_amp import read_groups
import numpy as np

def quant(values):
    return None if not values else {str(p):float(np.quantile(values,p)) for p in (0,.25,.5,.75,.9,1)}

def failure(r):
    a,l=GRID[r["rep"]]
    if not r["alive"]:return "death"
    under=r["a"]<a;over=r["l"]>l
    return "both" if under and over else "damage" if under else "loss" if over else "met"

def main():
    rr=gz(OUT/"witness-scores.json.gz");diagnosis={}
    for part in ("learning","validation"):
        pp=[r for r in rr if r["part"]==part]
        missed=[r for r in pp if not r["is_ref"]]
        feasible=[r for r in missed if r["cross_all"]]
        diagnosis[part]=dict(reference_gap_non_top=quant([-r["vs_ref_gap"] for r in missed]),
            reference_threshold=quant([r["cross_ref"]["infimum"] for r in missed if r["cross_ref"]]),
            all_threshold_non_top=quant([r["cross_all"]["infimum"] for r in feasible]),
            non_top=len(missed),never_all_initially_non_top=len(missed)-len(feasible),
            all_reachable_at_any_test_level=sum(any(r["tops"]) for r in pp),
            ref_initial_top_lost_at_8=sum(r["is_ref"] and not r["tops"][-1] for r in pp),
            direct_witness_positive=sum(r["vs_other_slope"]>1e-4 for r in pp),
            direct_witness_near=sum(abs(r["vs_other_slope"])<=1e-4 for r in pp),
            direct_witness_negative=sum(r["vs_other_slope"] < -1e-4 for r in pp))
    result={};examples=[]
    for panel in ("dev","confirm"):
        outcomes=defaultdict(Counter);pairs=defaultdict(Counter)
        for g in read_groups(panel):
            ref={r["rep"]:r for r in g["attempts"] if r["arm"]=="s1"}
            for r in g["attempts"]:
                t=r["arm"]
                if not t.startswith("s"):continue
                old=ref[r["rep"]]
                outcomes[t][failure(r)]+=1;pairs[t][failure(old)+"->"+failure(r)]+=1
                if panel=="confirm" and t=="s8" and g["kind"]=="C" and old["strict"] and not r["strict"] and old["boundary"]==r["boundary"]=="C":
                    examples.append(dict(world=g["world"],goal=r["goal"],rep=r["rep"],s1=[old["a"],old["l"]],s8=[r["a"],r["l"]],
                        first_old=old["path"][0][3] if old["path"] else None,first_new=r["path"][0][3] if r["path"] else None))
        result[panel]=dict(failures=outcomes,transitions=pairs)
    save(RESULT/"diagnostics.json",dict(witnesses=diagnosis,execution=result,
        illustrative_failures=sorted(examples,key=lambda x:(x["world"],x["rep"]))[:3]))
if __name__=="__main__":main()
