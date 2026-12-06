"""Seal night artifacts after production and learning workers drain."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
from time import time

from loop_archive import job_stats,refs_in
from night_portfolio_paths import ASSET, CLOCK, HERE, OUT, RAW, REPO, checked, cutoff, pin, read, save
from night_portfolio_report import diagnosis,final


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def run():
    jobs={q.name:read(q) for q in sorted((OUT/"jobs").glob("*.json"))}
    assert jobs and all(q["active_after"]==0 for q in jobs.values())
    docs=[REPO/"docs"/"m1-rep-15-portfolio-3-night-contract.md",diagnosis(),final()]
    outputs=[p for p in sorted(OUT.iterdir()) if p.is_file() and p.name not in ("assets.json","archive.json")]
    references=refs_in(read(p) for p in outputs if p.suffix==".json")
    for path in sorted(RAW.glob("*.log")):
        ref=pin(path)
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
                       remaining_at_archive=len(ordered)-len(verified)-len(faults)))
    summaries={}
    for name in ("diagnosis.json","training-production.json","fit-index.json","battle-evaluation.json","branch.json"):
        path=OUT/name
        if path.exists():
            summaries[name]=sha(path)
    result=dict(base=CLOCK["base"],clock=CLOCK,elapsed=time()-cutoff("start"),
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


if __name__=="__main__":
    run()
