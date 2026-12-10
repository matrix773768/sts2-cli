"""Keep all research evidence and remove only this study's Cargo intermediates."""
from argparse import ArgumentParser
from datetime import datetime
from pathlib import Path
from runpy import run_path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name("throughput-1.2")))
upstream=run_path(str(HERE.with_name("throughput-1.2")/"seal.py"))
from stability_entry import ASSET, POLICY, open_pin, pin, read, save, sha

ROOT=ASSET/"experiment-logs/throughput-2"
BASE="7c2566968a7c25844561b62582354bd741152ef0"
ordinary=upstream["ordinary"]
allocated_size=upstream["allocated_size"]


def input_pins():
    inherited=upstream["source_refs"]()
    tp1=HERE.with_name("throughput-1")
    summary=read(tp1/"archive.json")
    index=tp1/"external-index.json.gz"
    assert sha(index)==summary["index_sha256"] and sha(POLICY)==summary["policy"]
    required={f"experiment-logs/throughput-1/{name}" for name in (
        "holdout-panel/panel.json", "holdout-run/result.json", "o96-build-v3/artifact.json", "frozen-choice/selection.json")}
    extra=[ref for ref in read(index) if ref["path"] in required]
    assert {ref["path"] for ref in extra}==required
    parent_paths=set()
    for manifest in ROOT.glob("build-*/parent-tree.json"):
        for ref in read(manifest):
            if ref["path"] not in parent_paths:
                extra.append(ref)
                parent_paths.add(ref["path"])
    for ref in extra:
        open_pin(ref)
    return inherited+extra


def job_receipts():
    jobs=[]
    for folder in sorted(ROOT.iterdir()):
        if not (folder/"launch.json").is_file():
            continue
        slip,=(folder/"jobs").glob("*.json")
        job=read(slip)
        assert job["active_after"]==0
        launch=read(folder/"launch.json")
        resources=read(folder/"resources.json")
        if job["exit"]==0:
            assert read(folder/"result.json")["completed"]==launch["cases"]==resources["cases"]
        jobs.append(dict(name=folder.name, resource=pin(folder/"resources.json"), receipt=pin(slip),
                        complete=resources["cases"], exit=job["exit"], forced=job["forced"],
                        job_cpu_s=job["cpu"], job_wall_s=job["stop"]-job["start"], peak_mib=job["peak_mb"],
                        min_free=min((s["free_bytes"] for s in job["samples"]),default=None),
                        accumulated=max((s["tree_bytes"] for s in job["samples"]),default=0)))
    return jobs


def builds():
    results=[]
    for manifest in sorted(ROOT.glob("build-*/artifact.json")):
        data=read(manifest)
        open_pin(data["binary"])
        for ref in data["source"]:
            open_pin(ref)
        results.append(pin(manifest))
    return results


def checked(path, root):
    ordinary(path)
    assert path.resolve(strict=True)==path and path.is_relative_to(root), path


def tree_logical(root):
    return sum(path.stat().st_size for path in root.rglob("*") if path.is_file())


def cleanup():
    root=ROOT.resolve(strict=True)
    assert root==ASSET.resolve(strict=True)/"experiment-logs/throughput-2"
    before=tree_logical(root)
    free_before=shutil.disk_usage(root).free
    removed=[]
    for release in root.glob("build-*/target/release"):
        checked(release,root)
        for name in ("build", "deps", ".fingerprint", "incremental", "examples"):
            temp=release/name
            if not temp.is_dir():
                continue
            checked(temp,root)
            for path in temp.rglob("*"):
                checked(path,root)
            removed.append(dict(path=temp.relative_to(root).as_posix(),bytes=tree_logical(temp)))
            shutil.rmtree(temp)
    empty=[]
    for temp in root.glob("*/tmp"):
        checked(temp,root)
        for directory in sorted([temp,*temp.rglob("*")],key=lambda path:len(path.parts),reverse=True):
            checked(directory,root)
            if directory.is_dir() and not any(directory.iterdir()):
                directory.rmdir()
                empty.append(directory.relative_to(root).as_posix())
    return dict(time=datetime.now().astimezone().isoformat(), free_before=free_before,
                free_after=shutil.disk_usage(root).free, logical_before=before, logical_after=tree_logical(root),
                build_intermediates=removed, empty_temporary=empty)


def make():
    jobs=job_receipts()
    clean=ROOT/"cleanup.json"
    pre=builds()
    if not clean.exists():
        save(clean,cleanup())
    assert pre==builds()
    files=[]
    allocated=proofs=0
    pending=[]
    for path in sorted(ROOT.rglob("*")):
        ordinary(path)
        if path.is_file():
            ref=pin(path)
            files.append(ref)
            allocated+=allocated_size(path)
            proofs+=path.match("p[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9].json.gz")
            if path.name.endswith(".writing"):
                pending.append(ref)
    assert allocated<3_000_000_000
    if not pending:
        assert proofs==sum(job["complete"] for job in jobs)
    index=HERE/"external-index.json.gz"
    save(index,files)
    save(HERE/"archive.json",dict(base=BASE,policy=sha(POLICY),index_sha256=sha(index),files=len(files),
         logical=sum(ref["bytes"] for ref in files),allocated=allocated,proofs=proofs,pending=pending,
         jobs=jobs,builds=pre,cleanup=pin(clean),inputs=input_pins()))


def verify():
    manifest=read(HERE/"archive.json")
    index=HERE/"external-index.json.gz"
    assert sha(index)==manifest["index_sha256"] and manifest["policy"]==sha(POLICY)
    refs=read(index)
    assert len(refs)==manifest["files"] and manifest["inputs"]==input_pins()
    for ref in refs:
        assert open_pin(ref).stat().st_size==ref["bytes"]
    assert job_receipts()==manifest["jobs"] and builds()==manifest["builds"]
    print(f"Verified {len(refs)} files, {manifest['proofs']} complete FULL evidence files, {len(manifest['jobs'])} drained Jobs",flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--verify",action="store_true")
    if not cli.parse_args().verify:
        make()
    verify()
