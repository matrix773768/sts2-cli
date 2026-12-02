"""Seal the external collections and write the compact, relocatable Git ledger."""
import time
from collections import Counter
from config import *
from common import INDEX
from events import EVENT_EXE

def inventory():
    result=[];size=Counter();counts=Counter()
    for key in ("collections","plans","follow-plans","receipts","raw-qa","worlds","label-panel"):
        for p in sorted((OUT/key).rglob("*")):
            if p.is_file() and not p.name.endswith(("-wal","-shm")):
                entry=assets.entry(p);size[key]+=entry["size"];counts[key]+=1
                result.append(entry)
    for name in ("partition.json","world-partitions.json.gz","existing.json.gz","catalog.sqlite",
                 "boundary-occurrences.sqlite","production-closed.json"):
        entry=assets.entry(OUT/name);result.append(entry);size[name]=entry["size"];counts[name]=1
    write(OUT/"release-manifest.json.gz",dict(format="rep9b1-v1",objects=result,bytes=size,files=counts))
    print(sum(size.values()),len(result),flush=True)

def verify_release():
    from concurrent.futures import ThreadPoolExecutor
    manifest=read(OUT/"release-manifest.json.gz")
    with ThreadPoolExecutor(4) as workers:
        count=sum(1 for _ in workers.map(assets.verify,manifest["objects"]))
    legacy=json.loads((REPO/"experiments/m1-rep-9b/assets.json").read_bytes())
    assets.verify(legacy["data"]["witness-v01"])
    for model in legacy["models"].values():
        for key in ("weights","meta"):assets.verify(model[key])
    save_json(OUT/"seal-check.json",dict(verified_files=count,legacy_database=legacy["data"]["witness-v01"],
              verified_model_names=sorted(legacy["models"])))
    print("verified",count,flush=True)

def ledger():
    names=("labels","metrics","paired-metrics","boundary-stats","reader-check","acceptance","seal-check")
    reports={n:json.loads((OUT/(n+".json")).read_bytes()) for n in names}
    inventory=read(OUT/"release-manifest.json.gz")
    legacy=json.loads((REPO/"experiments/m1-rep-9b/assets.json").read_bytes())
    assets.verify(legacy["bundle"])
    manifest=assets.entry(OUT/"release-manifest.json.gz")
    data=dict(freeze="212f87dc5fa7debc4c79d66944ebbf9212978130",run=OUT.name,manifest=manifest,
         artifact_bytes=inventory["bytes"],artifact_files=inventory["files"],legacy_bundle=legacy["bundle"],
         latest=INDEX["models"]["latest"],native=assets.entry(EXE),independent_native=assets.entry(EVENT_EXE),
         partition=assets.entry(OUT/"partition.json"),reports={n:assets.entry(OUT/(n+".json")) for n in names},
         results=reports,training_updates=0,production_open=False)
    dest=REPO/"experiments/m1-rep-9b1/ledger.json";dest.parent.mkdir(parents=True,exist_ok=True)
    save_json(dest,data)

if __name__=="__main__":
    {"inventory":inventory,"verify":verify_release,"ledger":ledger}[sys.argv[1]]()
