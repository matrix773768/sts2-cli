"""Extend independent training ancestors with the already frozen OUTER-2 behavior."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import shutil
from time import perf_counter, sleep, time
import traceback

from bs_paths import DOMAINS, OUT, OV, RAW, open_pin, pin, read, save, sha
from bs_reuse import bridge, key
from guard import win
from ov_collect import BEHAVIOR

HERE = RAW / "training-worlds"
LEDGER = OUT / "training-world-progress.json"
FREEZE = OUT / "training-world-freeze.json"
LAB = None


def setup():
    import ov_collect
    global LAB
    ov_collect.RAW = HERE / "native-runtime"
    LAB = ov_collect.Research()


def assignment(index):
    base, size = DOMAINS["new_train"]
    assert 0 <= index < size
    return dict(role="new_train", seed=base+index, index=index, epsilon=BEHAVIOR[index%len(BEHAVIOR)],
                explore_key=key("new_train","behavior",index), boss_key=key("new_train","terminal",index))


def one(spec):
    path=HERE / f"{spec['seed']}.json.gz"
    if not path.exists():
        save(path,LAB.trajectory(spec))
    evidence=pin(path)
    data=bridge(dict(spec=spec,file=evidence))
    for row in data["labels"]:
        row["population"]={"OV2-natural":"BS3-natural","OV2-assay":"BS3-assay"}[row["population"]]
    return dict(spec=spec, evidence=evidence, labels=data["labels"], counts=data["counts"], rejected=data["rejected"])


def chunk(work):
    global LAB
    specs, limit=work
    batch=[]
    for spec in specs:
        if time()>=limit:
            break
        try:
            batch.append(one(spec))
        except Exception:
            error=dict(spec=spec,error=traceback.format_exc())
            asset=HERE / f"{spec['seed']}.json.gz"
            if asset.exists():
                error["evidence"]=pin(asset)
            batch.append(error)
            LAB.close()
            setup()
    return batch


def launch_gate(primary, supplement):
    completed=read(OUT/"production-progress.json")
    coverage=read(OUT/"reuse-ov2.json")["n"]
    if completed["planned"]<3*coverage or read(OUT/"supplement-progress.json")["planned"]<coverage:
        return None
    before=win.cpu_times()
    sleep(12)
    after=win.cpu_times()
    ratio=1-(after[0]-before[0])/(after[1]-before[1])
    observed=win.resources(RAW)
    if ratio>.84 or observed["ram_mb"]<6000:
        return None
    parent=read(primary)
    base=read(OV/"native-collector.json")
    proof=read(OV/"native-proof.json")
    return dict(at=datetime.now().astimezone().isoformat(), minimum_primary_requests=3*coverage,
                minimum_supplement_requests=coverage, primary_requests=completed["planned"],
                primary=sha(primary), supplement=sha(supplement), stop=parent["data_stop"],
                collector=base["binary"], proof=proof["binary"], resources=observed, cpu_fraction=ratio,
                domain=list(DOMAINS["new_train"]), lanes=2, batch=16, epsilon=list(BEHAVIOR),
                rule="new training worlds, same E2 policy and exact proof, original same-pool label reweighting")


def stream():
    primary=OUT/"production-freeze.json"
    supplement=OUT/"supplement-freeze.json"
    stop=datetime.fromisoformat(read(primary)["data_stop"]).timestamp()
    frozen=read(FREEZE) if FREEZE.exists() else None
    while frozen is None and time()+5400<stop:
        if supplement.exists() and (OUT/"supplement-progress.json").exists():
            frozen=launch_gate(primary,supplement)
        if frozen is None:
            sleep(60)
    if frozen is None:
        print("Base coverage or spare resources threshold not reached",flush=True)
        return
    if not FREEZE.exists():
        save(FREEZE,frozen)
    assert sha(primary)==frozen["primary"] and sha(supplement)==frozen["supplement"]
    assert stop==datetime.fromisoformat(frozen["stop"]).timestamp()
    for k in ("collector","proof"):
        open_pin(frozen[k])
    batches=read(LEDGER)["batches"] if LEDGER.exists() else []
    counter=Counter()
    for row in batches:
        counter.update(row["counts"])
    offset=sum(row["planned"] for row in batches)
    start=perf_counter()

    def receipt(reason):
        save(LEDGER,dict(stop=reason,counts=counter,batches=batches,wall_s=perf_counter()-start,
                         planned=offset,freeze=sha(FREEZE)))

    receipt("running")
    with ProcessPoolExecutor(max_workers=frozen["lanes"],initializer=setup) as pool:
        while time()<stop and shutil.disk_usage(RAW).free>8*2**30:
            specs=[assignment(i) for i in range(offset,offset+frozen["batch"])]
            groups=pool.map(chunk,[(specs[i:i+4],stop) for i in range(0,len(specs),4)])
            batch=[row for group in groups for row in group]
            counts=Counter()
            for row in batch:
                if "error" in row:
                    counts["engine_error"]+=1
                else:
                    counts["verified_worlds"]+=1
                    counts.update(row["counts"])
            file=HERE/"receipts"/f"{len(batches)+1:05d}.json.gz"
            save(file,dict(specs=specs,results=batch))
            counter.update(counts)
            batches.append(dict(planned=len(specs),attempted=len(batch),counts=counts,file=pin(file)))
            offset+=len(specs)
            print(offset,dict(counts),dict(counter),flush=True)
            if counts["engine_error"]>=3:
                receipt("systemic_native_error")
                raise RuntimeError("Three native errors in one independent world batch")
            receipt("running")
    receipt("time_line" if time()>=stop else "disk_reserve")


if __name__=="__main__":
    stream()
