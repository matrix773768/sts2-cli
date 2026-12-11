"""Re-read published FULL records using the legacy reader and match frozen X."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from runpy import run_path
from time import perf_counter, process_time
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.with_name("throughput-3")))
from audit_host import audit_lane
from tp71_build import HERE, OLD, ROOT, open_pin, pin, read, save

REFERENCES={"fixed":"encode-x", "holdout":"holdout-x", "extension":"capacity-x"}


def validate(jobs, workers):
    references={}
    start=perf_counter()
    cpu=process_time()
    child_cpu=0
    summaries={}
    meter=run_path(str(HERE.with_name("throughput-4")/"metrics.py"))["one"]
    detail=run_path(str(HERE.with_name("throughput-6")/"measure.py"))["detail"]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for name in jobs:
            folder=ROOT/name
            launch=read(folder/"launch.json")
            result=read(folder/"result.json")
            panel=open_pin(result["panel"])
            reference=REFERENCES[launch["panel"]]
            if reference not in references:
                path=OLD/"full-audit-output"/(reference+".json.gz")
                references[reference]=(pin(path), {row["id"]:row for row in read(path)["labels"]})
            frozen, by_id=references[reference]
            inputs=[(path,panel,None) for path in sorted(folder.glob("lane-*.jsonl"))]
            rows=[]
            for audited, work in pool.map(audit_lane, inputs):
                rows.extend(audited)
                child_cpu+=work
            rows.sort(key=lambda r:r["id"])
            assert len(rows)==launch["cases"]==result["completed"]==len({r["id"] for r in rows})
            assert len(list(folder.glob("p00-*.json.gz")))==len(rows) and not list(folder.rglob("*.writing"))
            for actual in rows:
                archived=by_id[actual["id"]]
                for field,(expected,observed) in ((k,(archived[k],actual[k])) for k in actual if k!="file"):
                    if expected!=observed:
                        save(folder/"tp71-first-difference.json",dict(field=field,expected=archived,observed=actual))
                        raise AssertionError((name,actual["id"],field))
            manifest=folder/"tp71-verified.json.gz"
            save(manifest,dict(baseline=frozen,labels=rows))
            info=detail(folder,meter)
            job,=(folder/"jobs").glob("*.json")
            resources=read(job)
            assert not resources["forced"] and not resources["active_after"] and not resources["exit"]
            info.update(full_semantic_equal=len(rows), verified=pin(manifest), job_receipt=pin(job),
                job_cpu_s=resources["cpu"],job_wall_s=resources["stop"]-resources["start"],
                min_free=min(row["free_bytes"] for row in resources["samples"]),peak_mib=resources["peak_mb"])
            summaries[name]=info
            phase=info["phases"][0]
            print(name,len(rows),round(phase["rate"],2), round(info["role_cpu_ms"]["collector_cpu_cycles"],2),
                  info["profiles"].get("tp71_queue_skipped"),flush=True)
    return dict(jobs=summaries,cpu_s=process_time()-cpu+child_cpu,wall_s=perf_counter()-start)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("report")
    cli.add_argument("jobs",nargs="+")
    cli.add_argument("--workers",type=int,default=8)
    args=cli.parse_args()
    assert all(s.isascii() and s.replace("-", "").isalnum() for s in (args.report,*args.jobs))
    save(ROOT/(args.report+".json"),validate(args.jobs,args.workers))
