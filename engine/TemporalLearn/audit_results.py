"""Audit admitted validation proofs and the final training exposure ledger."""
from collections import Counter, defaultdict
import importlib.util
from time import sleep,time

import numpy as np
import torch

from study_paths import OUT, RAW, REPO, ROOMS, TWO_A, cutoff, read, save, sha
from corpus import pinned
from corpus_io import DEPLOYED, G, N, NATURAL, encounter_code
from checkpoints_v2 import TRAINING, validate


def validation_receipt():
    spec=importlib.util.spec_from_file_location("temp2a_proof",REPO/"engine/TemporalProduction/audit_data.py")
    tool=importlib.util.module_from_spec(spec); spec.loader.exec_module(tool)
    d=read(OUT/"new-dev-index.json")
    store={x["path"]:x for x in d["batches"]}
    worlds=defaultdict(set);counts=Counter()
    for info in d["groups"]:
        p=pinned(store[info["shard"]])
        g=p["roots"][info["row"]]
        assert g["id"]==info["id"] and p["identity"]==d["identity"]
        assert g["split"]=="development"
        assert g["seed"] not in worlds[g["room"]]
        worlds[g["room"]].add(g["seed"])
        counts[g["enc"]]+=1
        entry=next(n for n in p["natural"] if n["id"]==g["natural"])
        assert entry["proof"]["kind"]=="separate-frozen-greedy-force-native"
        assert entry["proof"]["hp"]==g["choices"][0]["hp"]
        each={b["id"]:b for b in p["branches"]}
        a,*opts=g["choices"]
        bs=[each[b["record"]] for b in opts]
        for b in bs:tool.proof_status(b)
        tool.verify_indexes(g,entry["natural"],a,opts,bs)
    return dict(groups=len(d["groups"]),room_groups=d["counts"],all_worlds=len(set.union(*worlds.values())),
                room_worlds={r:len(s) for r,s in worlds.items()},encounters=dict(counts),
                proof_hashes_rebuilt=3*len(d["groups"]),
                source_worlds=len(d["sources"])*128,identity=sha(OUT/"new-dev-index.json"))


def dataset_receipt(step):
    index=read(OUT/"cache-index.json")
    meta,y=[],[]
    for entry in index["files"]:
        with np.load(RAW/entry["file"],allow_pickle=False) as d:
            meta.append(d["meta"]);y.append(d["target"])
    meta=np.concatenate(meta);y=np.concatenate(y)
    alias={tuple(x):i for i,x in zip(np.flatnonzero(meta[:,5]==DEPLOYED),meta[meta[:,5]==DEPLOYED,2:5],strict=True)}
    nmask=meta[:,1]==N
    removed=0
    for i in np.flatnonzero(meta[:,5]==NATURAL):
        k=tuple(meta[i,2:5])
        if k in alias:
            j=alias[k]
            assert y[i]==y[j] and np.array_equal(meta[i,7:],meta[j,7:])
            nmask[i]=False
            removed+=1
    assert removed==len(alias)==65345
    state_pin=read(OUT/"points"/f"{step:05}.json")["training"]
    path=RAW/state_pin["path"]
    assert sha(path)==state_pin["sha256"]
    state=torch.load(path,map_location="cpu",weights_only=False)
    validate(state,TRAINING,step)
    encounter_counts=read(TWO_A/"formal-metrics.json")["encounters"]
    enc={encounter_code(n):n for a in encounter_counts.values() for n in a}
    stats, distribution={},{}
    for i,room in enumerate(ROOMS):
        for tag in "GN":
            ok=meta[:,0]==i
            mask=(meta[:,1]==G) if tag=="G" else nmask
            visit=state["sampler"]["pools"][(i,tag)]["visits"]
            units=np.flatnonzero(ok & ((meta[:,5]==DEPLOYED) if tag=="G" else nmask))
            assert len(units)==len(visit)
            worlds,inv=np.unique(meta[units,2],return_inverse=True)
            seen=np.bincount(inv,weights=visit,minlength=len(worlds)).astype(np.int64)
            distribution[f"{room}/{tag}"]={str(w):int(v) for w,v in zip(worlds,seen,strict=True)}
            rows={}
            for k in np.unique(meta[ok&mask,6]):
                at=ok&mask&(meta[:,6]==k)
                values=y[at]; label=enc[int(k)]
                rows[label]=dict(samples=len(values),groups=len(values)//4 if tag=="G" else None,
                              worlds=len(np.unique(meta[at,2])),
                              loss_mean=float(values.mean()),loss_std=float(values.std()),
                              death=int((meta[at,8]==0).sum()),q05_q50_q95=np.quantile(values,[.05,.5,.95]).tolist())
            stats[f"{room}/{tag}"]=rows
    p=RAW/"training-world-visits.json.gz";save(p,distribution)
    save(OUT/"dataset-audit.json",dict(cache=sha(OUT/"cache-index.json"),rows=len(y),removed_aliases=removed,
         encounters=stats,world_exposure=dict(path=p.relative_to(RAW).as_posix(),sha256=sha(p))))

if __name__=="__main__":
    save(OUT/"new-dev-native-audit.json",validation_receipt())
    while not (OUT/"training-end.json").exists():
        if time()+45>=cutoff("research_stop"):raise TimeoutError("No completed training state")
        sleep(4)
    dataset_receipt(read(OUT/"training-end.json")["step"])
    print("Dataset and validation manifests verified",flush=True)
