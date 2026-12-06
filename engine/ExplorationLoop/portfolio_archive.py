"""Seal source digests, matrix and proof receipts after all Windows Jobs drain."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from time import time

from portfolio_paths import CLOCK, HERE, OUT, RAW, REPO, checked, cutoff, pin, read, save
from loop_archive import job_stats, refs_in


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def run():
    assert time()<cutoff("deadline")
    jobs={q.name:read(q) for q in sorted((OUT/"jobs").glob("*.json"))}
    assert jobs and all(q["active_after"]==0 for q in jobs.values())
    cat=read(OUT/"catalog.json")
    analysis=read(OUT/"analysis.json")
    term=read(OUT/"terminal-analysis.json")
    meta,_=checked(cat["fingerprint_manifest"])
    inputs=read(meta)
    for rel,value in inputs["ledger"].items():
        assert sha(REPO/rel)==value,rel
    local_witness=[]
    for q in sorted((REPO/"experiments/m1-rep-12j-hard-learn/review").glob("case-*/witness.json.gz")):
        local_witness.append(q)
    for tag in ("failure-diagnostic","failure-witness","failure-control","archive"):
        local_witness.append(REPO/f"experiments/m1-rep-14-loop-2-large/{tag}.json")
    outputs=[p for p in sorted(OUT.iterdir()) if p.is_file() and p.name not in ("assets.json","archive.json")]
    refs=refs_in([*inputs["assets"],*(read(p) for p in outputs if p.suffix==".json")])
    for q in RAW.glob("*.log"):
        ref=pin(q)
        refs[ref["path"]]=ref
    skips={v["asset"]["path"] for v in cat["gaps"] if "asset" in v}
    def validate(ref):
        assert time()<cutoff("deadline")
        if ref["path"] not in skips:
            checked(ref)
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(validate,refs.values()))
    assets_file=OUT/"assets.json"
    save(assets_file,dict(verified=len(refs)-len(skips),frozen_history=inputs["ledger"],
                          witness={p.relative_to(REPO).as_posix():sha(p) for p in local_witness},
                          files=[refs[k] for k in sorted(refs)],missing=sorted(skips)))
    docs=[REPO/"docs"/f"m1-rep-15-portfolio-{k}.md" for k in ("plan","0-contract","0-results","1-preliminary-results")]
    save(OUT/"archive.json",dict(base=CLOCK["base"],clock=CLOCK,elapsed=time()-cutoff("start"),
         completed=datetime.now().astimezone().isoformat(),assets=len(refs)-len(skips),policies=cat["distinct"],
         active=0,exits={k:job_stats(q) for k,q in jobs.items()},jobs={q:sha(OUT/"jobs"/q) for q in jobs},
         failures=[k for k,q in jobs.items() if q["exit"]],terminal_probes=sum(q["fights"] for q in term["probe"].values()),
         panels={k:v["n"] for k,v in analysis["panels"].items()},docs={p.name:sha(p) for p in docs},
         code={p.name:sha(p) for p in sorted(HERE.glob("portfolio_*.py"))},
         ledgers={p.name:sha(p) for p in [*outputs,assets_file]}))
    print("archived",len(refs)-len(skips),"pinned assets",len(jobs),"Windows Jobs; active=0",flush=True)


if __name__=="__main__":
    run()
