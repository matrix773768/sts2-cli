"""Retain replay evidence and release only intermediates made by this audit."""
from argparse import ArgumentParser
from datetime import datetime
import shutil

from entry import HERE, ROOT, ASSET, BASE, POLICY, read, save, sha, pin, open_pin


def regular(path):
    value=path.lstat()
    assert not value.st_file_attributes & 0x400,path
    return value


def snapshot():
    return sum(p.stat().st_size for p in ROOT.rglob("*") if p.is_file())


def clean():
    starts=shutil.disk_usage(ROOT).free
    before=snapshot()
    root=ROOT.resolve(strict=True)
    assert root.name=="throughput-0" and root.parent.name=="experiment-logs"
    assert root.parent.parent==ASSET.resolve(strict=True)
    build=(ROOT/"actor-wire/target").resolve(strict=True)
    assert build==root/"actor-wire/target"
    exe=open_pin(read(root/"actor-wire/artifact.json")["binary"]).resolve(strict=True)
    assert exe==build/"release/rep22_act2_0.exe"
    receipts=[]
    for folder in sorted(root.iterdir()):
        if folder.is_dir():
            jobs=list((folder/"jobs").glob("*.json"))
            assert len(jobs)==1,folder
            job=read(jobs[0])
            assert job["active_after"]==0,folder
            receipts.append(dict(name=folder.name,receipt=pin(jobs[0]),exit=job["exit"],
                                 cpu_s=job["cpu"],peak_mb=job["peak_mb"],
                                 wall_s=job["stop"]-job["start"]))
    paths=list(build.rglob("*"))
    removed=[]
    for p in paths:
        st=regular(p)
        if p.is_file() and p!=exe and p.suffix.lower() not in {".dll",".pdb"}:
            assert p.resolve(strict=True)==p and p.is_relative_to(build)
            p.unlink()
            removed.append([p.relative_to(root).as_posix(),st.st_size])
    for p in sorted(paths,key=lambda p:len(p.parts),reverse=True):
        if p.is_dir() and not any(p.iterdir()):
            p.rmdir()
    for d in root.glob("*/tmp"):
        if d.is_dir() and not any(d.iterdir()):
            assert d.resolve(strict=True)==d and d.is_relative_to(root)
            d.rmdir()
    open_pin(read(root/"actor-wire/artifact.json")["binary"])
    save(root/"cleanup.json",dict(time=datetime.now().astimezone().isoformat(),free_initial=211066847232,
         before=before,after=snapshot(),drive_free_before=starts,drive_free_after=shutil.disk_usage(ROOT).free,
         removed_logical_bytes=sum(n for _,n in removed),removed=removed,jobs=receipts))


def archive():
    jobs=[]
    refs=[]
    for path in sorted(ROOT.rglob("*")):
        regular(path)
        if path.is_file():
            refs.append(pin(path))
            if path.parent.name=="jobs" and path.suffix==".json":
                r=read(path)
                assert r["active_after"]==0
                jobs.append(r)
    index=HERE/"external-index.json.gz"
    save(index,refs)
    save(HERE/"archive.json",dict(base=BASE,policy=sha(POLICY),index_sha256=sha(index),
         files=len(refs),logical_bytes=sum(x["bytes"] for x in refs),jobs=len(jobs),
         cpu_s=sum(j["cpu"] for j in jobs),analysis=pin(ROOT/"analysis.json"),
         cleanup=pin(ROOT/"cleanup.json"),panel=pin(ROOT/"panel/panel.json")))


def verify():
    index=HERE/"external-index.json.gz"
    record=read(HERE/"archive.json")
    assert sha(index)==record["index_sha256"] and sha(POLICY)==record["policy"]
    refs=read(index)
    assert len(refs)==record["files"]
    for ref in refs:
        path=open_pin(ref)
        assert path.stat().st_size==ref["bytes"]
    print("verified",len(refs),"new files",record["jobs"],"closed jobs",record["logical_bytes"],flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--verify",action="store_true")
    args=cli.parse_args()
    if not args.verify:
        if not (ROOT/"cleanup.json").exists():
            clean()
        archive()
    verify()
