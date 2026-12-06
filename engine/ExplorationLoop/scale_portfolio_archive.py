"""Seal the independent study and check every Windows Job has drained."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
from time import time

from loop_archive import job_stats, refs_in
from scale_portfolio_paths import CLOCK, HERE, OUT, RAW, REPO, checked, cutoff, pin, read, save


def sha(file):
    return sha256(file.read_bytes()).hexdigest()


def run():
    assert time()<cutoff("deadline")
    jobs={file.name:read(file) for file in sorted((OUT/"jobs").glob("*.json"))}
    assert {"scale_portfolio_source","scale_portfolio_analyze"}<={j["module"] for j in jobs.values() if j["exit"]==0}
    assert any(j["module"]=="scale_portfolio_run" for j in jobs.values())
    assert all(j["active_after"]==0 for j in jobs.values())
    replay=read(OUT/"replay-index.json")
    result=read(OUT/"analysis.json")
    assert replay["revalidated"]==result["total_verified"]
    assert replay["revalidated"]==result["verified_rows"]
    assert result["panels"]["Hard"]["verified"]<=replay["revalidated"]
    outputs=[f for f in sorted(OUT.iterdir()) if f.is_file() and f.name not in ("archive.json","assets.json")]
    refs=refs_in(read(f) for f in outputs if f.suffix==".json")
    for f in sorted(RAW.iterdir()):
        if f.is_file() and f.suffix in (".log",".txt",".json"):
            ref=pin(f)
            refs[ref["path"]]=ref
    def verify(ref):
        assert time()<cutoff("deadline")
        checked(ref)
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(verify,refs.values()))
    asset_path=OUT/"assets.json"
    save(asset_path,dict(files=[refs[k] for k in sorted(refs)],verified=len(refs)))
    code=[*sorted(HERE.glob("scale_portfolio_*.py")),HERE/"test_scale_portfolio.py"]
    docs=[REPO/"docs"/f"m1-rep-15-portfolio-2b-{tag}.md" for tag in ("contract","results")]
    save(OUT/"archive.json",dict(base=CLOCK["base"],clock=CLOCK,elapsed=time()-cutoff("start"),
         finished=datetime.now().astimezone().isoformat(),verified=replay["revalidated"],
         attempted=replay["attempted"],complete_roots=result["complete_roots"],active=0,
         jobs={key:sha(OUT/"jobs"/key) for key in jobs},resource={key:job_stats(j) for key,j in jobs.items()},
         failure_jobs=[key for key,j in jobs.items() if j["exit"]],assets_verified=len(refs),
         code={f.name:sha(f) for f in code},docs={f.name:sha(f) for f in docs},
         ledgers={f.name:sha(f) for f in [*outputs,asset_path]}))
    print("sealed",len(refs),"assets",replay["revalidated"],"verified conditions",len(jobs),"Jobs, active=0",flush=True)


if __name__=="__main__":
    run()
