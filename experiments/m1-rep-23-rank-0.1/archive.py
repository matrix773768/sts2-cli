"""Archive the study windows and audit pinned external files."""
from argparse import ArgumentParser
from collections import Counter
from datetime import datetime,timedelta,timezone
from time import perf_counter

from run import BASE,HERE,PARENT,POLICY,ROOT,open_pin,pin,read,save,sha
from rank_inventory import read_gzip


def references(record):
    if isinstance(record,dict):
        if {"path","sha256","bytes"} <= record.keys():
            yield {k:record[k] for k in ("path","sha256","bytes")}
        else:
            for value in record.values():
                yield from references(value)
    elif isinstance(record,(list,tuple)):
        for value in record:
            yield from references(value)


def compute_time(file):
    run=read(file)
    totals=Counter()
    for row in run["records"]:
        for scenario in read_gzip(row["labels"]):
            for battle in scenario["options"]:
                if "technical" in battle:
                    totals["technical"]+=1
                    continue
                totals["FULL"]+=1
                totals[scenario["scenario"]["mode"]+"_FULL"]+=1
                totals["native_s"]+=battle["native_s"]
                totals["proof_s"]+=battle["proof_s"]
                totals["conditional_short_proofs"]+=battle["short_verified"]
    return dict(counts=totals,wall_s=run["wall_s"],workers=run["workers"])


def seal(primary):
    refs={}
    windows={}
    for name in primary:
        assert (ROOT/name/"result.json").is_file()
    for folder in sorted(ROOT.iterdir()):
        if not folder.is_dir():
            continue
        manifests=[p for p in (folder/"plan.json",folder/"result.json",folder/"artifact.json") if p.is_file()]
        jobs=[]
        for path in sorted((folder/"jobs").glob("*.json")):
            r=read(path)
            assert r["active_after"]==0,path
            jobs.append(dict(receipt=pin(path),log=pin(folder/r["log"]),wall_s=r["stop"]-r["start"],
                             cpu_s=r["cpu"],exit=r["exit"],forced=r["forced"],active_after=r["active_after"],
                             peak_mb=r["peak_mb"]))
        assert jobs,folder
        windows[folder.name]=dict(jobs=jobs,manifests=[pin(path) for path in manifests])
        for path in manifests:
            for ref in references(read(path)):
                assert refs.setdefault(ref["path"],ref)==ref
    for ref in references(windows):
        assert refs.setdefault(ref["path"],ref)==ref
    dest=HERE/"external-index.json"
    save(dest,[refs[n] for n in sorted(refs)])
    stats=compute_time(ROOT/"witness-v1/result.json")
    archive=dict(base=BASE,policy=sha(POLICY),parent_archive_sha256=sha(PARENT/"archive.json"),
                 sealed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),primary=primary,windows=windows,
                 witness=stats,external_index=dict(sha256=sha(dest),count=len(refs)))
    save(HERE/"archive.json",archive)
    return len(refs)


def verify():
    archive=read(HERE/"archive.json")
    path=HERE/"external-index.json"
    rows=read(path)
    assert archive["base"]==BASE and archive["policy"]==sha(POLICY)
    assert archive["parent_archive_sha256"]==sha(PARENT/"archive.json")
    assert archive["external_index"]==dict(sha256=sha(path),count=len(rows))
    assert len({r["path"] for r in rows})==len(rows)
    for i,row in enumerate(rows,1):
        open_pin(row)
        if i%100==0:
            print("verified",i,len(rows),flush=True)
    return len(rows)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--primary",nargs="+")
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    start=perf_counter()
    if args.verify:
        total=verify()
    else:
        assert args.primary
        total=seal(args.primary)
    print("archive",total,round(perf_counter()-start,2),flush=True)


if __name__=="__main__":
    main()
