"""Post-seal diagnostics for paired decision gains and the exported query API."""
from argparse import ArgumentParser
from statistics import fmean,median
from time import perf_counter

import torch

from bv_paths import OUT,read,save,sha
from bv_features import Codec
from evaluate import world_bootstrap
from infer_bv import Predictor


def run():
    torch.set_num_threads(1)
    marker=OUT/"confirmation-predictions.json.gz"
    data=read(marker)
    scores={}
    for r in data["rows"]:
        q=r["query"]
        if q["role"]=="marginal":
            scores[q["seed"],q["enc"],q["view"]]=r
    paired=[]
    for case in data["comparisons"]["marginal"]:
        enc=case["qa"]["enc"]
        a=scores[case["seed"],enc,0]
        b=scores[case["seed"],enc,1]
        delta=b["baseline"]["value"]-a["baseline"]["value"]
        effect=(float(case["predicted_hp"]>0)-float(delta>0))*case["mean_ref"]
        paired.append(dict(**case,control_delta=delta,BV64_minus_control_gain=effect))
    groups={k:[r for r in paired if k=="all" or r["kind"]==k] for k in ("all","card","upgrade")}
    comparisons={k:world_bootstrap((r["seed"],r["BV64_minus_control_gain"]) for r in v) for k,v in groups.items()}
    examples={}
    for role,x in groups.items():
        if role=="all":
            continue
        direct=[r for r in x if r["correct"] is not None]
        best=max((r for r in direct if r["correct"]),key=lambda r:abs(r["mean_ref"]))
        worst=max((r for r in direct if not r["correct"]),key=lambda r:abs(r["mean_ref"]))
        examples[role]=dict(hit=best,miss=worst)
    source=read(OUT/"plan-confirm.json.gz")["rows"]
    packets=[]
    for x in source[:32]:
        view=x["views"][0]
        p=view["public"]
        pool=[dict(encounter=q["enc"],hp=p["max"] if q["mode"]=="full" else p["hp"]) for q in view["queries"]]
        packets.append((p,pool))
    p,queries=next(r for r in packets if len(r[1])==6)
    runtime=Predictor()
    matched=runtime.score(p,queries)
    ground={(r["query"]["seed"],r["query"]["enc"],r["query"]["h"]):r["BV64"] for r in data["rows"]
            if r["query"]["role"]=="confirm"}
    seed=next(a["seed"] for a in source[:32] if a["views"][0]["public"] is p)
    for row in matched:
        expect=ground[seed,row["encounter"],row["hp"]]
        assert abs(row["expected_terminal_hp"]-expect["value"])<.0001,(row,expect)
    def timing(fn,count):
        rows=[]
        for _ in range(5):
            fn()
            t=perf_counter()
            for _ in range(count):
                fn()
            rows.append((perf_counter()-t)*1000/count)
        return median(rows)
    codec=Codec()
    ids=[];qids=[]
    for pub,qs in packets:
        b=codec.add_build(pub)
        j=codec.add_query(pub,qs[0]["encounter"],"public",qs[0]["hp"],"ordinary")
        ids.append(b)
        qids.append(j)
    system=codec.arrays()
    model=runtime.model
    with torch.inference_mode():
        results=dict(single_public_ms=timing(lambda:runtime.score(p,queries[:1]),50),
                     shared_six_public_ms=timing(lambda:runtime.score(p,queries),50),
                     individual_six_public_ms=timing(lambda:[runtime.score(p,[q]) for q in queries],10),
                     encoded_batch32_ms=timing(lambda:model(system.builds(torch.tensor(ids)),
                                       system.queries(torch.tensor(qids))),40))
    save(OUT/"sealed-supplement.json",dict(predictions=sha(marker),paired_control_gain=comparisons,
        examples=examples,public_api_matches=len(matched),timing=results))
    print("sealed inference",results,"pairs",comparisons,flush=True)


if __name__=="__main__":
    run()
