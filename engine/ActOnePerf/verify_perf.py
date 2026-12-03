"""Check reported experimental contracts and index the isolated temporary artifacts."""
import hashlib,json,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;repo=HERE.parents[1]
sys.path.insert(0,str(repo/"tools"))
import research_assets as assets
from summarize import read,maybe,out
def main():
    protocol=read("protocol");base=read("baseline");proof=read("equivalence")
    assert read("frozen-before")==read("frozen-after") and read("load")["worlds"]==229345
    ix=json.loads((repo/"experiments/m1-rep-11c/model-index.json").read_bytes())
    for x in [*ix["checkpoints"].values(),ix["combat"],ix["outside"],ix["frozen_baseline"],ix["retained_c_large"]]:assets.verify(x)
    all_runs=read("exclusive")+read("input-cost")+read("backends")+maybe("controlled-timing",[])+maybe("qualified-timing",[])
    for name,c in read("competition").items():
        assert all(v["worlds_per_s"]>0 for v in c["rates"].values())
        all_runs+=c["windows"]
    if (out/"cpu.json").exists():all_runs.append(read("cpu"))
    assert all(r["updates"]==256 and r["rng_digest"]==base["rng_digest"] for r in all_runs)
    for group in [proof,read("backend-equivalence"),maybe("deterministic-equivalence",{})]:
        for k,v in group.items():
            for x in (v,v["resume"]):
                assert x["samples_equal"] and x["rng_equal"] and x["sample_sha256"]==proof["baseline"]["sample_sha256"]
                assert x["accepted"]==all(q["max_abs"]<=1e-5 for q in x["errors"].values())
    log=assets.resolve("experiment-logs/rep11c1-perf")
    files=[assets.entry(p) for p in sorted(log.glob("*.pt"))]
    directory=repo/"docs";report=directory/"m1-rep-11c1-results.md"
    import re
    for target in re.findall(r"\]\(([^)]+)\)",report.read_text(encoding="utf8")):assert (directory/target).is_file()
    summary=dict(source=read("load")["checkpoint"],official_hashes_reverified=len(read("frozen-after")),full_world_count=229345,
        timing_windows=len(all_runs),timed_updates=256*len(all_runs),sample_hash=proof["baseline"]["sample_sha256"],temporary_checkpoints=files,
        elapsed_s=time.time()-protocol["start_epoch"],finished_epoch=time.time(),before_deadline=time.time()<protocol["hard_stop_epoch"])
    assert summary["before_deadline"]
    (out/"verification.json").write_text(json.dumps(summary,separators=(",",":")),encoding="utf8")
if __name__=="__main__":main()
