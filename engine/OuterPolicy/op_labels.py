"""Relabel the fixed historical trajectories without running native battles."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter,time

import numpy as np
import torch

from op_paths import OUT, OV, RAW, deadline, open_pin, pin, read, save, sha
from op_features import ProgressBV
from ov_features import query_lock
from ov_labels import label, store_arrays

FROZEN_FIELDS=("y","mask","original","projected","future","graph","kind","action","phase","boss","scalars","query","graphs","world_id")


def relabel(role,bv,limit=None):
    old_lock=read(OUT/"source-lock.json")["history"][role]
    original=OV/f"production-{role}.json"
    previous=OV/f"labels-{role}.json"
    assert old_lock["manifest"]==sha(original) and old_lock["legacy_labels"]==sha(previous)
    historical=read(previous)
    archived={p["spec"]["seed"]:p for p in read(original)["pins"]}
    assert tuple(map(tuple,historical["query_panel"]))==query_lock()
    shards=historical["index"][:limit]

    def load_shard(item):
        sources=[]
        for seed in item["worlds"]:
            receipt=archived[seed]
            data=read(open_pin(receipt["file"]))
            assert data["spec"]==receipt["spec"] and data["verified"] and data["result"]["arm"]=="B2-NBC"
            sources.append(data)
        return sources

    started=perf_counter()
    receipts=[]
    counts=Counter()
    out=RAW/"labels"/(role if limit is None else "probe-"+role)
    with ThreadPoolExecutor(max_workers=1) as prefetch:
        pending=None
        for i,item in enumerate(shards):
            if time()>=deadline("production"):
                break
            path=out/f"{i:05d}.npz"
            journal=out/f"{i:05d}.receipt.json"
            if journal.exists():
                receipt=read(journal)
                assert receipt["legacy"]==item["tensors"] and receipt["worlds"]==item["worlds"]
                open_pin(receipt["tensors"])
            else:
                rows=pending.result() if pending is not None else load_shard(item)
                pending=prefetch.submit(load_shard,shards[i+1]) if i+1<len(shards) and not (out/f"{i+1:05d}.receipt.json").exists() else None
                tick=perf_counter()
                arrays,meta,stats=label(rows,bv,"confirm" if role=="confirm" else role)
                legacy=open_pin(item["tensors"])
                with np.load(legacy,allow_pickle=False) as raw:
                    for key in FROZEN_FIELDS:
                        assert np.array_equal(arrays[key],raw[key]),(role,i,key)
                    assert arrays["state"].shape==raw["state"].shape
                assert len(meta)==item["rows"]
                assert np.isfinite(arrays["state"]).all() and np.isfinite(arrays["bv"]).all()
                assert (arrays["bv"][:,:4,:,3]==0).all()
                assert not arrays["mask"][np.array(["alt" in r for r in meta])].any()
                store_arrays(path,arrays)
                receipt=dict(tensors=pin(path),records=item["records"],legacy=item["tensors"],worlds=item["worlds"],
                             rows=len(meta),states=len(arrays["state"]),stats=stats,seconds=perf_counter()-tick,
                             source_fingerprints=[archived[s]["file"]["sha256"] for s in item["worlds"]])
                save(journal,receipt)
            counts.update(receipt["stats"])
            receipts.append(receipt)
            if (i+1)%8==0 or limit is not None:
                print(role,i+1,len(shards),dict(counts),"wall",round(perf_counter()-started,2),flush=True)
    result=dict(index=receipts,stats=counts,source=sha(original),legacy=sha(previous),device=bv.device,
                query_panel=query_lock(),complete=len(receipts)==len(shards),wall_s=perf_counter()-started,
                ordered_source_worlds=sum(len(r["worlds"]) for r in receipts),cache_hits=bv.hits,cache_misses=bv.misses,
                source_lock=sha(OUT/"source-lock.json"))
    save(OUT/(f"labels-{role}.json" if limit is None else f"label-probe-{role}.json"),result)
    print(role,result["complete"],result["stats"],result["wall_s"],flush=True)


def run(roles,device,probe):
    import ov_labels
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    ov_labels.BV_BATCH=192 if device=="cuda" else 96
    bv=ProgressBV(device)
    for role in roles:
        relabel(role,bv,probe)


if __name__=="__main__":
    cli=ArgumentParser(); cli.add_argument("roles",nargs="+",choices=("train","dev","confirm"))
    cli.add_argument("--device",default="cuda"); cli.add_argument("--probe",type=int)
    args=cli.parse_args()
    run(args.roles,args.device,args.probe)
