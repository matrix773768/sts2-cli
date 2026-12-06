"""Seal the dose-only run, its archived inputs, and recovered Windows jobs."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from time import time

from dose_paths import CLOCK,HERE,LOOP1,OUT,RAW,REPO,cutoff,open_pin,pin,read,save,sha
from loop_archive import job_stats,refs_in
from runtime_audit import identity


def main():
    assert time()<cutoff("deadline")
    jobs={p.name:read(p) for p in sorted((OUT/"jobs").glob("*.json"))}
    assert jobs and all(j["active_after"]==0 for j in jobs.values())
    ledgers=[p for p in sorted(OUT.iterdir()) if p.is_file() and p.name not in ("archive.json","assets.json")]
    analysis=read(OUT/"analysis.json")
    fit=read(OUT/"fit-complete.json")
    audit=read(OUT/"audit.json")
    assert audit["totals"]==read(OUT/"input-contract.json")["counts"]
    assert all(analysis["nested"].values())
    assert fit["e4"]["1"]["weights_exact"] and fit["e4"]["1"]["optimizer_exact"]
    final=read(OUT/"battle-final.json")
    for arm,stages in final["results"].items():
        for role,v in stages.items():
            if "result" not in v:continue
            assert v["point"]==final["choices"][arm][role]
            assert all(r["verified"]<=r["expected"] for r in v["result"]["panels"].values())
    base=identity()
    states=[read(p) for p in ledgers if p.suffix==".json"]
    assets=refs_in([*states,base])
    for path in sorted(RAW.rglob("*.log")):
        item=pin(path)
        assets[item["path"]]=item
    def check(ref):
        assert time()<cutoff("deadline")
        path=open_pin(ref)
        assert "bytes" not in ref or path.stat().st_size==ref["bytes"]
    with ThreadPoolExecutor(8) as workers:
        list(workers.map(check,assets.values()))
    manifest=OUT/"assets.json"
    save(manifest,dict(base=base,loop1=sha(LOOP1/"archive.json"),pins=[assets[k] for k in sorted(assets)]))
    docs=[REPO/"docs"/f"m1-rep-14-loop-1.1-{k}.md" for k in ("contract","results")]
    docs.append(REPO/"docs/m1-rep-14-loop-progress.md")
    save(OUT/"archive.json",dict(base=CLOCK["base"],clock=CLOCK,completed=datetime.now().astimezone().isoformat(),
         elapsed=time()-cutoff("start"),arms=fit["arms"],common=analysis["common"],active=0,assets_verified=len(assets),
         jobs={k:sha(OUT/"jobs"/k) for k in jobs},res={k:job_stats(q) for k,q in jobs.items()},
         failed=[k for k,q in jobs.items() if q["exit"]],data=audit["totals"],
         capability={a:{m:{p:r["verified"] for p,r in k["result"]["panels"].items()} if "result" in k
                        else "archived_JB" for m,k in pieces.items()} for a,pieces in final["results"].items()},
         docs={p.name:sha(p) for p in docs},
         code={p.name:sha(p) for p in sorted(HERE.glob("dose_*.py"))},
         ledgers={p.name:sha(p) for p in [*ledgers,manifest]}))
    print("archive",fit["arms"],len(assets),len(jobs),"Windows Jobs active 0",flush=True)


if __name__=="__main__":
    main()
