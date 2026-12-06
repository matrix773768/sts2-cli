"""Validate native, recovery and external evidence before the local commit."""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from time import time

import torch

from draw_paths import ASSET, BASE, CLOCK, HERE, OUT, RAW, REPO, WEIGHTS, cutoff, open_pin, pin, read, save, sha
from draw_fit import state

DOC=REPO/"docs/m1-rep-13-search-2.1-results.md"


def correct_control_metadata():
    """The first early-control receipts named the new cache; preserve corrected copies."""
    cov=read(OUT/"coverage.json")
    f=read(OUT/"fit.json")
    corrected={}
    for step in ("256","768","1536"):
        for arm,ref in f["controls"].get(step,{}).items():
            payload=state(ref)
            if payload["features"]==cov["source"]:
                repaired=ref
            else:
                assert payload["features"]==cov["feature"] and payload["id"]==arm and payload["step"]==int(step)
                payload["features"]=cov["source"]
                target=WEIGHTS/arm/f"{int(step):05}-frozen-features.pt"
                temp=target.with_suffix(".writing")
                torch.save(payload,temp)
                temp.replace(target)
                repaired=pin(target)
                restored=state(repaired)
                old=state(ref)
                assert set(restored)==set(old)
                for attr in ("model","optimizer","sampler","cpu_rng","cuda_rng","trace","step"):
                    equal_nested(restored[attr],old[attr])
            corrected.setdefault(step,{})[arm]=dict(original=ref,restorable=repaired)
    save(OUT/"control-index.json",dict(reconstructed=corrected,feature=cov["source"],
                                     outcome="only the restored input cache reference changed"))


def equal_nested(a,b):
    if isinstance(a,torch.Tensor):
        assert torch.equal(a,b)
    elif isinstance(a,dict):
        assert a.keys()==b.keys()
        for k in a:equal_nested(a[k],b[k])
    elif isinstance(a,(list,tuple)):
        for x,y in zip(a,b,strict=True):equal_nested(x,y)
    else:
        assert a==b


def asset_references(packets):
    assets={}
    def visit(obj):
        if isinstance(obj,dict):
            if isinstance(obj.get("path"),str) and isinstance(obj.get("sha256"),str):
                key=obj["path"]
                assert key not in assets or assets[key]["sha256"]==obj["sha256"],key
                assets[key]=obj
            else:
                for v in obj.values():visit(v)
        elif isinstance(obj,list):
            for v in obj:visit(v)
    for packet in packets:visit(packet)
    return assets


def verify_panel():
    design=read(OUT/"panel-design.json")
    ledger=read(OUT/"panel.json")
    roots=design["roots"]
    retained=ledger["results"]
    split={r["seed"] for r in read(BASE/"features-main.json")["roots"]}
    assert len(roots)==64 and {r["seed"] for r in roots}.isdisjoint(split)
    assert len({r["seed"] for r in roots})==64
    expected={z["root"]:z["recipe"] for z in roots}
    proofs=0
    refs=[]
    for item in retained:
        identity=expected[item["root"]]
        assert item["recipe"]==identity and "proof" in item
        p=read(open_pin(item["proof"]))
        q=read(open_pin(identity))
        assert p["recipe"]==identity and q["root"]["id"]==item["root"]
        refs.append(q["source"])
        assert set(p["folds"])=={"primary","holdout"}
        evaluated=set()
        for fold in p["folds"].values():
            by_candidate=defaultdict(dict)
            for r in fold:
                assert r["verified"] and r["proof"]["status"]=="verified"
                assert r["i"] not in by_candidate[r["candidate"]]
                by_candidate[r["candidate"]][r["i"]]=r["sample"]
                proofs+=1
            assert set(by_candidate)=={r["id"] for r in q["paths"]}
            candidates=list(by_candidate.values())
            assert set(candidates[0])==set(range(8))
            assert all(row==candidates[0] for row in candidates)
            samples=set(candidates[0].values())
            assert len(samples)==8 and evaluated.isdisjoint(samples)
            evaluated.update(samples)
    assert len(retained)==64
    assert proofs==sum(x["routes"] for x in retained)
    return proofs,refs


def archive():
    assert time()<cutoff("deadline")
    art=read(OUT/"coverage.json")
    for k,v in art["schema"].items():
        source=HERE/("draw_model.py" if k=="model" else "draw_cache.py")
        assert sha(source)==v,source
    fix=read(OUT/"control-index.json")["reconstructed"]
    assert len(fix)==3 and all(len(k)==2 for k in fix.values())
    labels,refs=verify_panel()
    jobs={j.name:read(j) for j in sorted((OUT/"jobs").glob("*.json"))}
    assert jobs and all(d["active_after"]==0 for d in jobs.values())
    successful={v["module"] for v in jobs.values() if v["exit"]==0}
    assert successful=={"draw_sources","draw_panel","draw_gate","draw_cache","draw_fit",
                        "draw_eval","draw_shadow","draw_native_checks"}
    native=ASSET/"engine-builds/rep12a1-v1/simulation/crates"
    sources=[native/"sts2-core/src"/r for r in
             ("cards.rs","lib.rs","enchantment_hooks.rs","combat_loop.rs","relic_effects/unceasing_top.rs")]
    sources.extend(native/"sts2-content/src/relics"/f for f in
                   ("common.rs","event_reward.rs","neow_relics.rs","shop_event.rs"))
    files=[f for f in OUT.iterdir() if f.is_file() and f.name not in ("assets.json","archive.json")]
    refs.extend(pin(RAW/r["log"]) for r in jobs.values())
    refs.extend(pin(q) for q in sources)
    raw=asset_references([refs,*[read(f) for f in files if f.suffix==".json"]])

    def verify(ref):
        assert time()<cutoff("deadline")
        return open_pin(ref)

    with ThreadPoolExecutor(6) as readers:
        total=sum(1 for _ in readers.map(verify,raw.values()))
    assets=OUT/"assets.json"
    save(assets,dict(external=[raw[k] for k in sorted(raw)],previous_archive=sha(BASE/"archive.json")))
    paths={k:sha(OUT/"jobs"/k) for k in jobs}
    temp=dict(clock=CLOCK,finish=datetime.now().astimezone().isoformat(),seconds=time()-cutoff("start"),
              report=sha(DOC),jobs=paths,active=sum(j["active_after"] for j in jobs.values()),
              failed_attempts=[k for k,v in jobs.items() if v["exit"]!=0],
              verified_assets=total,specialized_native_proofs=labels,
              ledger={q.name:sha(q) for q in [*files,assets]})
    save(OUT/"archive.json",temp)
    print("Archived",total,"assets,",labels,"specialized routes,",len(jobs),"drained Jobs.",flush=True)


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("mode",choices=("fix-controls","archive"))
    args=parser.parse_args()
    (correct_control_metadata if args.mode=="fix-controls" else archive)()
