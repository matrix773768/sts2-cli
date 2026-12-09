"""Seal ACT2-REVIEW assets, original source bindings, and Windows Job receipts."""
from argparse import ArgumentParser
from hashlib import sha256
from time import time

from review_job import ASSET, BASE, HERE, POLICY, ROOT, open_pin, pin, read, sha
from render_review import json_write


def text_hash(path):
    return sha256(path.read_text("utf8").encode()).hexdigest()


def refs_in(value):
    if isinstance(value,dict):
        if set(value)=={"path","bytes","sha256"}:
            yield value
        else:
            for child in value.values():
                yield from refs_in(child)
    elif isinstance(value,list):
        for child in value:
            yield from refs_in(child)


def local_files():
    names=[p for p in HERE.iterdir() if p.suffix in (".md",".py",".rs",".json") and p.name not in ("archive.json","external-index.json")]
    for folder in sorted(HERE.glob("case-[0-9][0-9]")):
        names.extend(p for p in folder.iterdir() if p.suffix in (".md",".json"))
    return sorted(names)


def seal():
    assert not (HERE/"archive.json").exists()
    locks={}

    def add(ref):
        current=locks.setdefault(ref["path"],ref)
        assert ref==current,ref["path"]

    jobs={}
    starts=[]
    stops=[]
    for folder in sorted(ROOT.iterdir()):
        if not folder.is_dir():
            continue
        receipt,=folder.glob("jobs/*.json")
        job=read(receipt)
        assert job["active_after"]==0
        starts.append(job["start"])
        stops.append(job["stop"])
        jobs[folder.name]=dict(receipt=pin(receipt),exit=job["exit"],active_after=job["active_after"],
                               wall_s=job["stop"]-job["start"],cpu_s=job["cpu"],peak_mb=job["peak_mb"])
        for pat in ("*.log","*.json","*.json.gz","cases/*.json.gz","jobs/*.json"):
            for path in folder.glob(pat):
                add(pin(path))
        for k in ("artifact.json","result.json"):
            if (folder/k).exists():
                for ref in refs_in(read(folder/k)):
                    add(ref)
    for path in (HERE/"materials.json",HERE/"selection.json",*HERE.glob("case-*/evidence.json")):
        for ref in refs_in(read(path)):
            add(ref)
    policy=read(POLICY)
    for ref in (policy["engine"],policy["jb"],policy["b40"],*policy["outside"].values()):
        add(pin(open_pin(ref)))
    refs=[locks[k] for k in sorted(locks)]
    for ref in refs:
        open_pin(ref)
    json_write(HERE/"external-index.json",refs)
    json_write(HERE/"archive.json",dict(base=BASE,policy=sha(POLICY),jobs=jobs,
        native_work_window_s=max(stops)-min(starts),first_job_to_seal_s=time()-min(starts),
        external_count=len(refs),external_bytes=sum(r["bytes"] for r in refs),
        external_index_sha256=text_hash(HERE/"external-index.json"),
        files={p.relative_to(HERE).as_posix():text_hash(p) for p in local_files()}))


def verify():
    manifest=read(HERE/"archive.json")
    index=HERE/"external-index.json"
    assert manifest["base"]==BASE and manifest["policy"]==sha(POLICY)
    assert manifest["external_index_sha256"]==text_hash(index)
    refs=read(index)
    assert len(refs)==manifest["external_count"]
    for ref in refs:
        open_pin(ref)
    for label,item in manifest["jobs"].items():
        assert read(open_pin(item["receipt"]))["active_after"]==0,label
    for name,match in manifest["files"].items():
        assert text_hash(HERE/name)==match,name
    print(f"Verified {len(refs)} external assets and {len(manifest['jobs'])} drained Windows Jobs")


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--verify",action="store_true")
    args=cli.parse_args()
    if not args.verify:
        seal()
    verify()


if __name__=="__main__":
    main()
