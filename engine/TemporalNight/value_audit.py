"""Verify exact sample-order contracts and quantify training corpus concentration."""
from collections import Counter
import hashlib
from time import perf_counter, sleep, time

import numpy as np
import torch

from night_paths import OUT, arm_directory, cutoff, historical, read, save, sha
from encode_corpus import Cache
from sampling import Sampler
from corpus_io import manifest
from corpus import pinned


def parent_state(step):
    row=read(historical.OUT/"points"/f"{step:05}.json")
    r=row["training"]
    f=historical.RAW/r["path"]
    assert sha(f)==r["sha256"]
    return torch.load(f,map_location="cpu",weights_only=False)["sampler"]


def eq_state(expected, current):
    assert expected["rng"]==current["rng"]
    assert expected["duplicates"]==current["duplicates"]
    for k,p in expected["pools"].items():
        q=current["pools"][k]
        assert p["at"]==q["at"] and p["epochs"]==q["epochs"]
        assert np.array_equal(p["perm"],q["perm"]) and np.array_equal(p["visits"],q["visits"])


def canonical_tape(cache):
    sampler=Sampler(cache)
    pending=[];blocks={"matched":[],"continued":[]}
    for step in range(1,65537):
        pending.append(sampler.next().astype("<i4",copy=False))
        if step%512==0:
            ref=dict(end=step,batches=len(pending),sha256=hashlib.sha256(np.stack(pending).tobytes()).hexdigest())
            blocks["matched" if step<=32768 else "continued"].append(ref)
            pending=[]
        if step in historical.STEPS:
            eq_state(parent_state(step),sampler.state())
    return blocks


def concentration(cache):
    by={}
    for room in (0,1):
        r=historical.ROOMS[room]
        gp=cache.pools[room,"G"]
        ii=gp[:,None]+np.arange(4)
        rows=cache.meta[gp]
        _,seen=np.unique(rows[:,2], return_counts=True)
        _,fights=np.unique(rows[:,2:4],axis=0,return_counts=True)
        hp=cache.meta[ii,8]
        ds=hp[:,0]-hp[:,1]
        pairs=hp[:,:,None]-hp[:,None,:]
        j,k=np.triu_indices(4,1)
        all_gap=pairs[:,j,k]
        by[r]=dict(groups=len(gp),worlds=len(seen),fights=len(fights),world_max=int(seen.max()),fight_max=int(fights.max()),
                   worlds_effective=float(seen.sum()**2/(seen.astype(np.float64)**2).sum()),
                   same_HP_all_four=int((np.ptp(hp,axis=1)==0).sum()),near_ties=int((ds==0).sum()),
                   nearest_signed_mu=float(ds.mean()),nearest_delta_sd=float(ds.std()),
                   total_ties=int((all_gap==0).sum()),latest_branch_wins=int((hp[:,2:]>hp[:,0,None]).sum()),
                   all_death=int((hp.max(1)==0).sum()))
    return by


def verify_near():
    data,_=manifest()
    passed=0
    third=Counter()
    for ref in data["shards"]:
        if not ref["admit"]:
            continue
        shard=pinned(ref)
        pairs=pinned(shard["proofs"]["pairs"])["rows"]
        for i in ref["admit"]:
            g=pairs[i]
            if g["split"]!="train":
                continue
            a,b,c,d=g["choices"]
            assert a["category"]=="deployed" and b["category"]=="nearest_old"
            assert abs(a["score"]-b["score"])<=min(abs(a["score"]-e["score"]) for e in (c,d))+1e-6
            third[d["category"]]+=1
            passed+=1
    assert passed==65345
    return dict(groups=passed,third_category=dict(third))


def run():
    torch.set_num_threads(1)
    cache=Cache()
    started=perf_counter()
    report=OUT/"value/sample-audit.json"
    expected=canonical_tape(cache)
    samples=concentration(cache)
    del cache
    near=verify_near()
    save(report,dict(blocks=expected,concentration=samples,nearest_provenance=near,
                     seconds=perf_counter()-started,matched_archived_sampler_steps=list(historical.STEPS)))
    print("TEMP-2B sampler checkpoints and production nearest identity exactly verified",flush=True)
    while time()+30<cutoff("value_safe"):
        arms=("N1","N2","B","T1")
        end={a:arm_directory(a)/"end.json" for a in arms}
        verification={}
        for arm in arms:
            base=expected["continued" if arm in ("N1","N2") else "matched"]
            paths=sorted((arm_directory(arm)/"points").glob("*.json"))
            for file in paths:
                ref=read(file)
                actual=ref["sample_blocks"]
                assert actual==base[:len(actual)],(arm,ref["step"])
            verification[arm]=dict(points=len(paths),all_blocks_match=True,end=read(end[arm])["step"] if end[arm].exists() else None)
        save(OUT/"value/paired-order.json",verification)
        if all(f.exists() for f in end.values()):
            return
        sleep(25)


if __name__=="__main__":
    run()
