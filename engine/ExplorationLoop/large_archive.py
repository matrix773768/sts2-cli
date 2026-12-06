"""Verify asset digests and seal the completed research run."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from time import time

from large_paths import CLOCK, HERE, LOOP1, OUT, RAW, REPO, cutoff, open_pin, pin, read, save, sha
from loop_archive import job_stats, refs_in
from runtime_audit import identity
from shared_paths import OUT as SHARED


def run():
    assert time()<cutoff("deadline")
    jobs={p.name:read(p) for p in sorted((OUT/"jobs").glob("*.json"))}
    assert jobs and all(x["active_after"]==0 for x in jobs.values())
    analysis=read(OUT/"analysis.json")
    progress=read(OUT/"generation-progress.json")
    assert analysis["complete"] and len(analysis["generations"])==len(progress["points"])
    final=read(OUT/"final.json")
    complete_final={}
    for role, p in final["results"].items():
        assert p["point"]==final["choices"][role]
        if "result" in p:
            complete_final[role]={panel:{"verified":q["verified"],"expected":q["expected"]}
                                  for panel,q in p["result"]["panels"].items()}
        else:
            complete_final[role]="frozen J-B"
    base=identity()
    assert base["weight"]==progress["base"]
    engine=read(SHARED/"build.json")["binary"]
    code=[*sorted(HERE.glob("large_*.py")),HERE/"loop1_fit.py",HERE/"loop1_play.py",HERE/"test_large_metrics.py"]
    docs=[REPO/"docs"/f"m1-rep-14-loop-2-large-{key}.md" for key in ("contract","results")]
    docs.append(REPO/"docs/m1-rep-14-loop-progress.md")
    ledgers=[p for p in sorted(OUT.iterdir()) if p.is_file() and p.name not in ("archive.json","assets.json")]
    refs=refs_in([base,engine,*(read(f) for f in ledgers if f.suffix==".json")])
    for p in [*RAW.glob("*.log"),*RAW.rglob("*.failure.json.gz")]:
        file=pin(p)
        refs[file["path"]]=file
    def check(ref):
        assert time()<cutoff("deadline")
        asset=open_pin(ref)
        assert "bytes" not in ref or asset.stat().st_size==ref["bytes"]
    with ThreadPoolExecutor(8) as workers:
        list(workers.map(check,refs.values()))
    asset_path=OUT/"assets.json"
    save(asset_path,dict(base=base,research_native=engine,old_loop_archive=sha(LOOP1/"archive.json"),
                         assets=[refs[k] for k in sorted(refs)]))
    save(OUT/"archive.json",dict(base=CLOCK["base"],clock=CLOCK,elapsed=time()-cutoff("start"),
         finished=datetime.now().astimezone().isoformat(),totals=analysis["totals"],active=sum(q["active_after"] for q in jobs.values()),
         jobs={k:sha(OUT/"jobs"/k) for k in jobs},resource={k:job_stats(q) for k,q in jobs.items()},
         failures=[k for k,q in jobs.items() if q["exit"]],assets_verified=len(refs),capability=complete_final,
         code={p.name:sha(p) for p in code},docs={p.name:sha(p) for p in docs},ledgers={p.name:sha(p) for p in [*ledgers,asset_path]}))
    print("sealed",len(refs),"external assets",len(jobs),"jobs, active=0",flush=True)


if __name__=="__main__":
    run()
