"""Index local and external audit evidence and verify its frozen fingerprints."""
from argparse import ArgumentParser
from pathlib import Path

from audit_entry import ACT2, ASSET, BASE, OUTER4, REPO, ROOT, open_pin, pin, read, save, sha


HERE=Path(__file__).resolve().parent
INDEX=HERE/"external-index.json.gz"
PLAN=HERE/"archive.json"


def references(value):
    if isinstance(value,dict):
        if "path" in value and "sha256" in value:
            yield value
        else:
            for item in value.values():
                yield from references(item)
    elif isinstance(value,list):
        for item in value:
            yield from references(item)


def archive(names):
    assets={}
    jobs={}
    results={}
    historical={}
    for path in (OUTER4/"play-confirm.json", ACT2/"confirm-v1/result.json"):
        manifest=read(path)
        reference=(pin(path) if path.is_relative_to(ASSET)
                   else dict(repo_path=path.relative_to(REPO).as_posix(),sha256=sha(path)))
        historical[path.parent.name]=dict(manifest=reference,shards=[p["raw"] for p in manifest["parts"]])
    for folder in sorted(ROOT.iterdir()):
        log_dirs=folder/"jobs"
        receipts=sorted(log_dirs.glob("*.json"))
        if folder.name not in names and not receipts:
            continue
        assert len(receipts)==1,(folder,receipts)
        receipt=read(receipts[0])
        assert not receipt["active_after"]
        log=folder/receipt["log"]
        assert log.is_file()
        jobs[folder.name]=dict(receipt=pin(receipts[0]),log=pin(log),exit=receipt["exit"],
                               active_after=receipt["active_after"],cpu_s=receipt["cpu"],
                               wall_s=receipt["stop"]-receipt["start"],peak_mb=receipt["peak_mb"])
        for path in sorted(p for p in folder.iterdir() if p.is_file() and
                           (p.suffix==".json" or p.suffixes==[".json",".gz"])):
            assets[path.relative_to(ROOT).as_posix()]=pin(path)
        for field in ("identity.json","artifact.json","result.json","summary.json"):
            path=folder/field
            if not path.exists() or folder.name not in names:
                continue
            data=read(path)
            results.setdefault(folder.name,{})[field]=pin(path)
            for item in references(data):
                path=ASSET/item["path"]
                if path.is_relative_to(ROOT):
                    assert path.stat().st_size==item["bytes"]
                    assets[path.relative_to(ROOT).as_posix()]=item
    assert names <= jobs.keys() and all(jobs[name]["exit"]==0 for name in names)
    save(INDEX,dict(jobs=jobs,assets=assets,original=historical,primary=results))
    save(PLAN,dict(base=BASE,index_sha256=sha(INDEX),external_root=ROOT.relative_to(ASSET).as_posix(),
                   named_results=sorted(names),verified_sources={name:files["manifest"] for name,files in historical.items()},
                   job_count=len(jobs),external_files=len(assets),external_bytes=sum(r["bytes"] for r in assets.values())))


def verify(full):
    assert read(PLAN)["index_sha256"]==sha(INDEX)
    index=read(INDEX)
    names=set(read(PLAN)["named_results"])
    assert names<=index["primary"].keys()
    for job in index["jobs"].values():
        receipt=read(open_pin(job["receipt"]))
        open_pin(job["log"])
        assert receipt["active_after"]==0 and job["exit"]==receipt["exit"]
    for ref in index["assets"].values():
        path=ASSET/ref["path"]
        assert path.stat().st_size==ref["bytes"]
        if full or path.parent.name!="worlds":
            open_pin(ref)
    for history in index["original"].values():
        ref=history["manifest"]
        manifest=open_pin(ref) if "path" in ref else REPO/ref["repo_path"]
        assert sha(manifest)==ref["sha256"]
        assert [p["raw"] for p in read(manifest)["parts"]]==history["shards"]
        if full:
            for part in history["shards"]:
                open_pin(part)
    print("Verified",len(index["assets"]),"new external files and",
          len(index["jobs"]),"worker receipts",flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("runs",nargs="*")
    cli.add_argument("--verify",action="store_true")
    cli.add_argument("--full-hashes",action="store_true")
    args=cli.parse_args()
    if not args.verify:
        assert args.runs
        archive(set(args.runs))
    verify(args.full_hashes)
