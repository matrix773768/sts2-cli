"""Independently read legacy evidence, verify receipts and emit a small label index."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import gzip
from hashlib import sha256
from time import perf_counter, process_time

from recovery import ROOT
from stability_entry import ASSET, TP0, TP1, open_pin, pin, read, save
from bench import ARM, CORE, p, query_for, rank_native, without_times


@lru_cache(maxsize=3)
def roster(path):
    obj=read(path)
    cases=obj["cases"] if "cases" in obj else [case for menu in obj["menus"] for case in menu["group"]]
    by_id={case["id"]:case for case in cases}
    assert len(by_id)==len(cases)
    return by_id


def audit_lane(data):
    ledger, panel, historical=data
    cpu_start=process_time()
    cases=roster(panel)
    audits=[]
    with ledger.open("rb") as stream:
        for line in stream:
            assert line.endswith(b"\n"), ledger
            row=p.orjson.loads(line)
            ident=row["id"]
            path=ledger.parent/f"p{row['phase']:02}-{ident:05}.json.gz"
            body=path.read_bytes()
            file=dict(path=path.relative_to(ASSET).as_posix(),sha256=sha256(body).hexdigest(),bytes=len(body))
            item=p.orjson.loads(gzip.decompress(body))
            assert file==row["file"] and (historical is None or item["digest"]==historical[ident]),path
            case=cases[ident]
            proof=item["proof"]
            assert proof["verified"] is True and not proof["invalid"],path
            semantic=without_times(proof)
            core=sha256(p.orjson.dumps({key:semantic[key] for key in CORE},option=p.orjson.OPT_SORT_KEYS)).hexdigest()
            assert core==item["digest"]==row["digest"],path
            complete=sha256(p.orjson.dumps(semantic,option=p.orjson.OPT_SORT_KEYS)).hexdigest()
            assert proof["seed"]==case["menu"]["seed"] and proof["arm"]==ARM and proof["query"]==query_for(case),path
            rank_native.equal(case["source"],proof["entry"]["source"],rank_native.INVENTORY)
            target=(proof["status"],int(proof["hp"] if proof["win"] else 0),len(proof["actions"]),proof["short_verified"])
            assert target==tuple(case["expected"][k] for k in ("terminal","Y","actions","short_verified")),path
            assert sum(m["host"]["jobs"] for m in item["meters"])==1+row["short"]==1+proof["short_verified"],path
            assert row["end"]>=row["verified"]>=row["collected"]>=row["start"],path
            audits.append(dict(id=ident,digest=core,full_proof=complete,file=file,act=case["act"],tier=case["tier"],
                               label=list(target),seed=proof["seed"],option=case["option"],condition=case["scenario"]["key"]))
    return audits,process_time()-cpu_start


def expected_by_panel(panel):
    if panel==TP0/"panel/panel.json":
        from bench import meters_of
        return meters_of(read(TP0/"prod6b/result.json"))
    if panel==TP1/"holdout-panel/panel.json":
        prior={}
        for row in read(TP1/"holdout-run/result.json")["rows"]:
            assert prior.setdefault(row["id"],row["digest"])==row["digest"]
        return prior
    historical=ROOT.with_name("throughput-1.1")/"extension"
    assert read(historical/"result.json")["panel"]==pin(panel)
    prior={}
    for ledger in historical.glob("lane-*.jsonl"):
        with ledger.open("rb") as stream:
            for line in stream:
                row=p.orjson.loads(line)
                ident=row["id"]
                if row["phase"]==0:
                    assert ident not in prior
                    prior[ident]=row["digest"]
    return prior


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("name")
    cli.add_argument("prefixes",nargs="+")
    cli.add_argument("--workers",type=int,default=8)
    args=cli.parse_args()
    assert args.name.isascii() and args.name.replace("-", "").isalnum()
    wall=perf_counter()
    cpu_start=process_time()
    output=ROOT/args.name
    output.mkdir(exist_ok=False)
    jobs=[]
    historical={}
    seen={}
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for folder in sorted(ROOT.iterdir()):
            if not folder.name.startswith(tuple(args.prefixes)) or not (folder/"launch.json").exists():
                continue
            launch=read(folder/"launch.json")
            result=read(folder/"result.json")
            panel=open_pin(result["panel"])
            if panel not in historical:
                historical[panel]=expected_by_panel(panel)
            bundles=((ledger,panel,historical[panel]) for ledger in sorted(folder.glob("lane-*.jsonl")))
            lanes=list(pool.map(audit_lane,bundles))
            audited=sorted((r for rows,cpu in lanes for r in rows),key=lambda r:r["id"])
            assert len(audited)==launch["cases"]==result["completed"]==len({r["id"] for r in audited}),folder
            assert len(audited)==len(list(folder.glob("p00-*.json.gz"))) and not list(folder.glob("*.writing")),folder
            for row in audited:
                key=(panel,row["id"])
                previous=seen.setdefault(key,(row["full_proof"],row["file"]))
                if previous[0]!=row["full_proof"]:
                    save(output/"first-difference.json",dict(job=folder.name,expected_digest=previous[0],
                                                         expected_file=previous[1],actual=row))
                    raise RuntimeError(f"full untimed proof differs: {key}")
            labels=output/(folder.name+".json.gz")
            digest=sha256(p.orjson.dumps([(r["id"],r["digest"]) for r in audited])).hexdigest()
            save(labels,dict(job=folder.name,panel=result["panel"],reference=digest,labels=audited))
            jobs.append(dict(job=folder.name,labels=pin(labels),reference=digest,cases=len(audited),
                             worker_cpu_s=sum(cpu for rows,cpu in lanes)))
            print(folder.name,len(audited),digest,flush=True)
    assert jobs
    save(output/"results.json",dict(jobs=jobs,wall=perf_counter()-wall,cases=sum(job["cases"] for job in jobs),
        worker_cpu_s=sum(job["worker_cpu_s"] for job in jobs),coordinator_cpu_s=process_time()-cpu_start))


if __name__=="__main__":
    main()
