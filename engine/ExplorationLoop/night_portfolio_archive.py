"""Seal night artifacts after production and learning workers drain."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
from time import time

from loop_archive import job_stats,refs_in
from night_portfolio_paths import ASSET, CLOCK, HERE, OUT, RAW, REPO, checked, cutoff, pin, read, save
from night_portfolio_report import diagnosis,final


def sha(path):
    data=path.read_bytes()
    if path.suffix in {".json",".md",".py"}:
        data=data.replace(b"\r\n",b"\n")
    return sha256(data).hexdigest()


def ledger_references(outputs, closed_logs):
    empty_hash=sha256(b"").hexdigest()
    historical=[]
    ledgers=[]
    for path in outputs:
        if path.suffix!=".json":
            continue
        data=read(path)
        if path.name.endswith("-stop-assets.json"):
            kept=[]
            for ref in data["files"]:
                if ref["path"] in closed_logs and ref.get("bytes")==0 and ref["sha256"]==empty_hash:
                    historical.append(dict(ledger=path.name,snapshot=ref,final=closed_logs[ref["path"]]))
                else:
                    kept.append(ref)
            data=dict(data,files=kept)
        ledgers.append(data)
    return refs_in(ledgers),historical


def run():
    jobs={q.name:read(q) for q in sorted((OUT/"jobs").glob("*.json"))}
    assert jobs and all(q["active_after"]==0 for q in jobs.values())
    docs=[REPO/"docs"/"m1-rep-15-portfolio-3-night-contract.md",diagnosis(),final()]
    outputs=[p for p in sorted(OUT.iterdir()) if p.is_file() and p.name not in ("assets.json","archive.json")]
    closed_archive_logs={}
    for receipt in jobs:
        log=RAW/(receipt.removesuffix(".json")+".log")
        if log.name.startswith("night_portfolio_archive-") and log.is_file():
            ref=pin(log)
            closed_archive_logs[ref["path"]]=ref
    references,historical=ledger_references(outputs,closed_archive_logs)
    for path in sorted(RAW.glob("*.log")):
        if path.name.startswith("night_portfolio_archive-") and path.with_suffix(".json").name not in jobs:
            continue
        ref=pin(path)
        assert ref["path"] not in references or references[ref["path"]]["sha256"]==ref["sha256"], path
        references[ref["path"]]=ref
    for path in sorted(RAW.rglob("*.failure.json.gz")):
        ref=pin(path)
        references[ref["path"]]=ref
    ordered=sorted(references)
    verified=[]
    faults=[]
    def verify(key):
        try:
            checked(references[key])
        except (OSError,ValueError) as err:
            return dict(path=key,error=str(err))
        return None
    with ThreadPoolExecutor(10) as pool:
        for lo in range(0,len(ordered),256):
            if time()+45>=cutoff("archive"):
                break
            part=ordered[lo:lo+256]
            for key,result in zip(part,pool.map(verify,part),strict=True):
                if result is None:
                    verified.append(key)
                else:
                    faults.append(result)
    manifest=OUT/"assets.json"
    save(manifest,dict(files=[references[k] for k in ordered],rehashed=len(verified),faults=faults,
                       historical_open_archive_logs=historical,
                       remaining_at_archive=len(ordered)-len(verified)-len(faults)))
    summaries={}
    for name in ("diagnosis.json","training-production.json","fit-index.json","battle-evaluation.json","branch.json"):
        path=OUT/name
        if path.exists():
            summaries[name]=sha(path)
    result=dict(base=CLOCK["base"],clock=CLOCK,elapsed=time()-cutoff("start"),repo_text_hash="sha256-lf-v1",
                finished=datetime.now().astimezone().isoformat(),active=0,rehashed=len(verified),assets=len(ordered),
                archive_faults=faults,verified_stages=summaries,manifest=sha(manifest),
                failed_or_stopped_jobs=[name for name,s in jobs.items() if s["exit"]],
                jobs={name:sha(OUT/"jobs"/name) for name in jobs},
                resource={name:job_stats(z) for name,z in jobs.items()},
                code={f.name:sha(f) for f in sorted(HERE.glob("night_portfolio_*.py"))},
                docs={f.name:sha(f) for f in docs},ledgers={f.name:sha(f) for f in outputs})
    save(OUT/"archive.json",result)
    print("night archive",len(verified),len(ordered),"fingerprints;",len(jobs),"drained Jobs",flush=True)
    if faults or not (len(verified)==len(ordered)):
        print("archive verification exceptions",len(faults),len(ordered)-len(verified),flush=True)


def seal_reclaimed():
    """Capture the final guard receipt after it closes the archive log."""
    path=OUT/"archive.json"
    manifest=OUT/"assets.json"
    record=read(path)
    assets=read(manifest)
    assert record["manifest"]==sha(manifest)
    assert record["rehashed"]==record["assets"] and not record["archive_faults"]
    assert all(sha(REPO/"docs"/name)==value for name,value in record["docs"].items())
    assert all(sha(HERE/name)==value for name,value in record["code"].items())
    files={r["path"]:r for r in assets["files"]}
    for receipt in sorted((OUT/"jobs").glob("*.json")):
        if receipt.name in record["jobs"]:
            assert sha(receipt)==record["jobs"][receipt.name]
            continue
        row=read(receipt)
        assert row["module"]=="night_portfolio_archive" and row["active_after"]==0 and row["exit"]==0
        ref=pin(RAW/(receipt.stem+".log"))
        assert ref["path"] not in files
        checked(ref)
        files[ref["path"]]=ref
        record["jobs"][receipt.name]=sha(receipt)
        record["resource"][receipt.name]=job_stats(row)
    assets.update(files=[files[key] for key in sorted(files)],rehashed=len(files))
    save(manifest,assets)
    record.update(rehashed=len(files),assets=len(files),manifest=sha(manifest),elapsed=time()-cutoff("start"),
                  finished=datetime.now().astimezone().isoformat())
    save(path,record)
    print("sealed",len(files),"assets and",len(record["jobs"]),"drained Jobs",flush=True)


if __name__=="__main__":
    run()
