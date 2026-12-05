"""Add one eligible first chronological root per independent world and room."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import os
import threading
from time import time, perf_counter

# New disk namespace for the unchanged TEMP-2A source and branch workers.
os.environ["TEMP2A_RUN"]="dev-2b-v1"

from study_paths import DEV_RANGE, OUT, ROOMS, TWO_A, REPO, cutoff, read, seal, sha, stamp
import branch_collector
from prod_paths import RAW as SOURCE_RAW, checked, pin, write
from source_pool import BLOCK, SourceSupply

QUOTA=512
WAVE=128


def run():
    policy=read(TWO_A/"source-contract.json")
    safe=[*policy["reserved_ranges"],policy["legacy_training_range"],policy["new_seed_range"]]
    assert all(DEV_RANGE[0]>=a+n or sum(DEV_RANGE)<=a for a,n in safe)
    identity=read(TWO_A/"production-identity.json")
    for name,expected in identity["implementation"].items():
        assert sha(REPO/"engine/TemporalProduction"/name)==expected
    contract=dict(role="independent development only", range=list(DEV_RANGE), quota_per_room=QUOTA,
                  maximum_groups_per_room_world=1, wave=WAVE, producer=sha(TWO_A/"production-identity.json"),
                  selection="earliest natural entrance per room, first eligible TEMP-2A root; exact frozen candidate rule")
    attest=seal(OUT/"new-dev-contract.json",contract)
    index=OUT/"new-dev-index.json"
    data=read(index) if index.exists() else dict(identity=attest, batches=[], sources=[], groups=[])
    if data["identity"]!=attest:
        raise ValueError("Development namespace mismatch")
    selected={(x["room"],x["seed"]) for x in data["groups"]}
    counts=Counter(x["room"] for x in data["groups"])
    done={x["seed"] for x in data["sources"]}
    binary=checked(identity["compact"]["binary"])
    SOURCE_RAW.mkdir(parents=True,exist_ok=True)
    supply=SourceSupply(10)
    original=branch_collector.choose
    def one(*args,**kwargs):
        roots,stats=original(*args,**kwargs)
        return roots[:1],stats
    # This intake rule trims additional roots, leaving the original options,
    # continuation, candidate selector and forced native replay unchanged.
    branch_collector.choose=one
    local=threading.local()
    collectors=[]
    def batch(args):
        bid,rows=args
        path=SOURCE_RAW/"group-shards"/f"{bid}.json.gz"
        if path.exists():
            old=read(path)
            assert old["identity"]==attest and old["keys"]==[[r["seed"],r["offset"],r["room"]] for r in rows]
            return pin(path),old
        if not hasattr(local,"c"):
            local.c=branch_collector.Collector(binary)
            collectors.append(local.c)
        kept,naturals,branches,audits=[],[],[],[]
        for spec in rows:
            entry,group,branch,checks=local.c.explore(dict(spec,split="development"))
            naturals.append(entry)
            kept.extend(group)
            branches.extend(branch)
            audits.extend(checks)
        local.c.verify(audits)
        assert all("proof" in row for row in branches)
        pack=dict(identity=attest,keys=[[r["seed"],r["offset"],r["room"]] for r in rows],
                  natural=naturals,roots=kept,branches=branches)
        write(path,pack,sync=True)
        return pin(path),pack
    try:
        with ThreadPoolExecutor(12) as workers, ThreadPoolExecutor(10) as src:
            for first in range(DEV_RANGE[0],sum(DEV_RANGE),WAVE):
                if first in done:
                    continue
                if time()+55>=cutoff("validation_stop") or all(counts[r]>=QUOTA for r in ROOMS):
                    break
                t=perf_counter()
                initial=list(src.map(supply.block,range(first,first+WAVE,BLOCK)))
                ready={}
                for _,rows,*_ in initial:
                    for e in rows:
                        k=e["room"],e["seed"]
                        if counts[k[0]]<QUOTA and k not in selected:
                            ready.setdefault(k,e)
                ordered=sorted(ready.values(),key=lambda x:(x["seed"],x["room"]))
                for offset in range(0,len(ordered),64):
                    if time()+22>=cutoff("validation_stop"):
                        break
                    if all(counts[r]>=QUOTA for r in ROOMS):
                        break
                    chunk=[x for x in ordered[offset:offset+64] if counts[x["room"]]<QUOTA]
                    tasks=[(f"{first}-{offset}-{i}",chunk[i:i+6]) for i in range(0,len(chunk),6)]
                    for ref,packed in workers.map(batch,tasks):
                        if any(x["path"]==ref["path"] for x in data["batches"]):
                            continue
                        data["batches"].append(ref)
                        for j,g in enumerate(packed["roots"]):
                            k=g["room"],g["seed"]
                            if counts[k[0]]<QUOTA and k not in selected:
                                selected.add(k); counts[k[0]]+=1
                                data["groups"].append(dict(id=g["id"],room=k[0],seed=k[1],shard=ref["path"],row=j))
                    data["counts"]=dict(counts)
                    write(index,data,sync=True)
                data["sources"].append(dict(seed=first,pins=[x[0] for x in initial],seconds=perf_counter()-t))
                data["counts"]=dict(counts)
                write(index,data,sync=True)
                print("Validation",first,dict(counts),flush=True)
    finally:
        for c in collectors:
            c.close()
    data["counts"]=dict(counts)
    write(index,data,sync=True)

if __name__=="__main__":
    run()
