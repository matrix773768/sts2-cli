"""Seal this study's evidence and verify its frozen baseline files."""
from argparse import ArgumentParser
from runpy import run_path
import shutil

from affinity_run import CAP, HERE, ROOT, PREVIOUS, read, save
from stability_entry import ASSET, POLICY, TP0, open_pin, pin, sha

prior_archive = run_path(str(HERE.with_name("throughput-1.1") / "archive.py"))
allocated_size, ordinary = prior_archive["allocated_size"], prior_archive["ordinary"]


def source_refs():
    prior = HERE.with_name("throughput-1.1")
    frozen = read(prior / "archive.json")
    index = prior / "external-index.json.gz"
    assert sha(POLICY) == frozen["policy"] and sha(index) == frozen["index_sha256"]
    desired = {p.relative_to(ASSET).as_posix() for p in (PREVIOUS / "extension").glob("lane-*.jsonl")}
    desired.update((PREVIOUS / name).relative_to(ASSET).as_posix() for name in
                   ("extension/result.json", "freeze-extension/panel.json.gz"))
    core = [ref for ref in read(index) if ref["path"] in desired]
    assert {ref["path"] for ref in core} == desired
    first = HERE.with_name("throughput-0")
    first_index = first / "external-index.json.gz"
    first_manifest = read(first / "archive.json")
    assert sha(first_index) == first_manifest["index_sha256"] and first_manifest["policy"] == frozen["policy"]
    fixed_reference = (TP0 / "prod6b/result.json").relative_to(ASSET).as_posix()
    selected, = (ref for ref in read(first_index) if ref["path"] == fixed_reference)
    sources = [*core, *frozen["inputs"], first_manifest["panel"], selected]
    for ref in sources:
        open_pin(ref)
    return sources


def receipts():
    jobs=[]
    for folder in sorted(path for path in ROOT.iterdir() if path.is_dir()):
        path, = (folder/"jobs").glob("*.json")
        record=read(path)
        assert record["active_after"] == 0
        resources=read(folder/"resources.json")
        jobs.append(dict(name=folder.name, job=pin(path), complete=resources["cases"],
                         cpu=record["cpu"], wall=record["stop"]-record["start"], peak_mb=record["peak_mb"],
                         exit=record["exit"], forced=record["forced"], monitor=resources,
                         free=min((s["free_bytes"] for s in record["samples"]),default=None)))
    return jobs


def cleanup():
    root=ROOT.resolve(strict=True)
    assert root == ASSET.resolve(strict=True) / "experiment-logs/throughput-1.2"
    removed=[]
    for temp in root.glob("*/tmp"):
        ordinary(temp)
        for child in sorted([temp, *temp.rglob("*")], key=lambda path:len(path.parts), reverse=True):
            ordinary(child)
            assert child.resolve(strict=True)==child and child.is_relative_to(root)
            if child.is_dir() and not any(child.iterdir()):
                child.rmdir()
                removed.append(child.relative_to(root).as_posix())
    return removed


def build():
    jobs=receipts()
    empty=cleanup()
    refs=[]
    evidence=allocated=0
    uncommitted=[]
    for path in sorted(ROOT.rglob("*")):
        ordinary(path)
        if not path.is_file():
            continue
        ref=pin(path)
        allocated+=allocated_size(path)
        evidence+=path.match("p[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9].json.gz")
        refs.append(ref)
        if path.name.endswith(".writing"):
            uncommitted.append(ref)
    if all(job["exit"]==0 for job in jobs):
        assert evidence==sum(job["complete"] for job in jobs) and not uncommitted
    logical=sum(ref["bytes"] for ref in refs)
    assert allocated < CAP, allocated
    index=HERE/"external-index.json.gz"
    save(index,refs)
    save(HERE/"archive.json",dict(index_sha256=sha(index), policy=sha(POLICY), upstream=source_refs(),
         files=len(refs), full_files=evidence, incomplete=uncommitted, logical=logical, allocated=allocated,
         free_after=shutil.disk_usage(ROOT).free, removed_empty_dirs=empty, jobs=jobs))


def verify():
    manifest=read(HERE/"archive.json")
    index=HERE/"external-index.json.gz"
    assert sha(index)==manifest["index_sha256"] and manifest["upstream"]==source_refs()
    refs=read(index)
    for ref in refs:
        assert open_pin(ref).stat().st_size==ref["bytes"]
    assert len(refs)==manifest["files"] and manifest["jobs"]==receipts()
    print(f"{len(refs)} verified files, {manifest['full_files']} FULL artifacts, {len(manifest['jobs'])} drained Jobs",flush=True)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--verify",action="store_true")
    if not parser.parse_args().verify:
        build()
    verify()
