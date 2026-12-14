"""Verify the interrupted experiment without resuming workers or modifying the job."""
from night import *
from replay3 import get,history,publish,surviving
from audit3 import validate_panel,extract,compare
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import orjson,gzip


def partial():
    folder=JOB/"panels/check-legacy"
    plan=read(folder/"plan.json")
    assert not (folder/"result.json").exists()
    assert plan["seeds"]==list(range(3170100000,3170101024))
    assert plan["spec"]["mode"]=="legacy"
    refs,invalid=surviving()
    present=set(refs)|set(invalid)
    for seed in present:
        item=read(folder/f"{seed}.receipt.json")
        assert seed in plan["seeds"] and item["spec"]==plan["spec"]
    assert set(int(p.name.split(".")[0]) for p in folder.glob("*.json.gz"))==present
    status,proof=Counter(),Counter()
    with ThreadPoolExecutor(max_workers=3) as pool:
        for key,result in zip(refs,pool.map(extract,refs.values()),strict=True):
            seed,fields,count,details,outcome,spec=result
            assert spec==plan["spec"] and key==seed and not details
            status[outcome]+=1
            proof.update(count)
    missing=[seed for seed in plan["seeds"] if seed not in refs]
    assert missing
    return dict(status=status,proof=proof,receipts=len(present),valid=len(refs),planned=len(plan["seeds"]),
        missing=missing,zero_filled={str(k):v for k,v in invalid.items()},absent=len(plan["seeds"])-len(present),
        sha256=sha256(orjson.dumps([r["sha256"] for r in refs.values()])).hexdigest())


def old(index,g):
    name="train-B"+str(g)
    records=read(open_pin(get(index,HISTORY/f"audit/{name}.json.gz")))
    rows=[]
    for r in records:
        m=r["metrics"]
        rows.append([r["seed"],[m["clear1"],m.get("reach2",0),m["clear2"]] if r["resolved"] else None])
    return dict(name=name,attempts=len(rows),rows=rows,status=Counter(r["status"] for r in records),
        sampled=sum(r["sampled"] for r in records if r["resolved"]),
        changes=sum(r["overrides"] for r in records if r["resolved"]))


def compact(data):
    return {k:v for k,v in data.items() if k!="rows"}


def paired(left,right):
    reduced=dict(right,rows=[[s,v[:3] if v else None] for s,v in right["rows"]])
    return compare(left,reduced)


def index_job():
    files=sorted((p for p in JOB.rglob("*") if p.is_file() and p.relative_to(JOB).parts[0]
                  not in ("locks","runtime")),key=lambda p:p.as_posix())
    with ThreadPoolExecutor(max_workers=4) as pool:
        refs=list(pool.map(pin,files))
    path=HOME/"external-index.json.gz"
    if path.exists():
        assert read(path)==refs
    else:
        with path.open("xb") as f:
            f.write(gzip.compress(orjson.dumps(refs),mtime=0))
    return dict(count=len(refs),bytes=sum(x["bytes"] for x in refs),sha256=sha256(path.read_bytes()).hexdigest())


def main():
    verify_backend()
    start=read(JOB/"start.json")
    assert start["base"]==BASE and start["backend"]==BACKEND
    assert start["official"]==sha256(POLICY.read_bytes()).hexdigest()
    previous=read(JOB/"models/M0.json")["checkpoint"]
    old_models=read(TWO/"checkpoints.json")
    assert previous==old_models["B1"]["parent"]
    open_pin(previous)
    checkpoints={}
    for g in range(1,4):
        name=f"M{g}"
        c=read(JOB/f"checkpoints/{name}.json")
        assert c["parent"]==previous and c["generation"]==g and c["updates"]==192
        previous=c["checkpoint"]
        assert read(JOB/f"models/{name}.json")==dict(method="mask",alpha=.3,checkpoint=previous)
        open_pin(previous)
        checkpoints[name]=c
    assert checkpoints["M1"]["experience"]==old_models["B1"]["experience"]
    index=history()
    controls={g:old(index,g) for g in (1,2,3)}
    completed={}
    for name in ("pilot-mask","mask-2","mask-3"):
        a=validate_panel(name)
        assert a==read(JOB/f"analysis/{name}.json.gz")
        completed[name]=a
        print(name,a["status"],flush=True)
    comparisons={f"G{g}":paired(controls[g],completed[f"mask-{g}"]) for g in (2,3)}
    part=partial()
    host=[orjson.loads(line) for line in (JOB/"host.jsonl").read_bytes().splitlines()]
    report=dict(base=BASE,root=JOB.relative_to(ASSET).as_posix(),start=start["when"],deadline=start["deadline"],
        state="interrupted",partial=part,host=dict(samples=len(host),last=host[-1],
            last_time=datetime.fromtimestamp(host[-1]["time"],END.tzinfo).isoformat(),
            min_free=min(x["free"] for x in host),peak_load=max(x["mem"]["load"] for x in host)),
        complete={k:compact(v) for k,v in completed.items()},
        control={v["name"]:compact(v) for v in controls.values()},paired=comparisons,
        checkpoints=checkpoints,probe=read(JOB/"probe.json"),index=index_job())
    replay=read(HOME/"replay.json")["check-legacy"]
    assert part["status"]==replay["status"] and part["sha256"]==replay["sha256"]
    publish("recovery.json",report)
    print(part["status"],report["index"],flush=True)


if __name__=="__main__":
    main()
