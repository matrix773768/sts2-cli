"""Reclaim the study's verified replicas and index the retained audit evidence."""
from argparse import ArgumentParser
from datetime import datetime
from hashlib import sha256
from runpy import run_path
import shutil

from run import ASSET, BASE, CAP, HERE, POLICY, ROOT, now, open_pin, pin, read, save, sha
from pipeline import p

legacy=run_path(str(HERE.with_name("throughput-1.2")/"seal.py"))
ordinary=legacy["ordinary"]
allocated_size=legacy["allocated_size"]
INDEX=HERE/"external-index.json.gz"
MANIFEST=HERE/"archive.json"
PRESEALED=ROOT/"preseal.json.gz"


def check_path(path):
    ordinary(path)
    assert path.resolve(strict=True)==path and path.is_relative_to(ROOT),path


def clean():
    assert ROOT.resolve(strict=True)==ASSET.resolve(strict=True)/"experiment-logs/throughput-4.1"
    removed=[]
    for folder in ROOT.glob("*/tmp"):
        for name in ("capacity.bin","capacity.json"):
            path=folder/"native-pool"/name
            if not path.is_file():
                continue
            check_path(path)
            known=sha(p.native.W/name)
            assert sha(path)==known
            removed.append(dict(path=path.relative_to(ROOT).as_posix(),allocated=allocated_size(path),source_sha256=known))
            path.unlink()
        for path in sorted([folder,*folder.rglob("*")],key=lambda key:len(key.parts),reverse=True):
            check_path(path)
            if path.is_dir() and not any(path.iterdir()):
                path.rmdir()
    return removed


def jobs():
    entries={}
    for launch in sorted(ROOT.glob("*/launch.json")):
        folder=launch.parent
        config=read(launch)
        receipts=list((folder/"jobs").glob("*.json"))
        if not receipts:
            assert folder.name=="independent-audit" and now()>=datetime.fromisoformat(config["deadline"])
            log,=folder.glob("audit-*.log")
            assert b"ImportError: cannot import name 'ASSET'" in log.read_bytes()
            import guard
            original=config["supervisor"]
            assert guard.win.process_identity(original["pid"])!=original
            entries[folder.name]=dict(input=pin(launch),receipt=None,cases=0,exit=None,
                                      missing_exit_receipt=True,failure_log=pin(log))
            continue
        receipt,=receipts
        info=read(receipt)
        assert info["active_after"]==0
        cases=0
        if (folder/"result.json").is_file():
            assert not info["exit"] and not info["forced"]
            cases=read(folder/"result.json")["completed"]
            assert cases==config["cases"]==read(folder/"resources.json")["cases"]
        entries[folder.name]=dict(input=pin(launch),receipt=pin(receipt),cases=cases,exit=info["exit"],
            cpu_s=info["cpu"],wall_s=info["stop"]-info["start"],peak_mib=info["peak_mb"],
            free_min=min(row["free_bytes"] for row in info["samples"]),
            observed_bytes=max((row.get("tree_bytes",0) for row in info["samples"]),default=0))
    return entries


def sources():
    repo=HERE.parents[1]
    return {path.relative_to(repo).as_posix():sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
            for path in sorted(HERE.glob("*.py"))}


def prepare():
    clean_log=ROOT/"cleanup.json"
    if not clean_log.exists():
        save(clean_log,clean())
    entries={}
    for result in sorted(ROOT.glob("*/result.json")):
        (receipt,)=(result.parent/"jobs").glob("*.json")
        info=read(receipt)
        assert info["active_after"]==info["exit"]==0
        for path in sorted(result.parent.rglob("*")):
            check_path(path)
            if path.is_file():
                ref=pin(path)
                entries[ref["path"]]=dict(ref=ref,mtime=path.stat().st_mtime_ns,allocated=allocated_size(path))
    assert entries
    save(PRESEALED,entries)
    print(len(entries),"files presealed from closed production Jobs",flush=True)


def make():
    entries=jobs()
    study=read(ROOT/"study.json")
    assert study["base"]==BASE and study["policy"]==sha(POLICY)
    audit,=ROOT.glob("legacy-audit*/results.json")
    full={key:row["cases"] for key,row in entries.items() if row["cases"]}
    assert {row["job"]:row["cases"] for row in read(audit)["jobs"]}==full
    for ref in [*study["controls"],study["predecessor_plan"]]:
        open_pin(ref)
    log=ROOT/"cleanup.json"
    if not log.exists():
        save(log,clean())
    prepared=read(PRESEALED) if PRESEALED.is_file() else {}
    index=[]
    size=0
    for file in sorted(ROOT.rglob("*")):
        check_path(file)
        if not file.is_file() or file==PRESEALED:
            continue
        cached=prepared.get(file.relative_to(ASSET).as_posix())
        if cached:
            stats=file.stat()
            assert stats.st_size==cached["ref"]["bytes"] and stats.st_mtime_ns==cached["mtime"],file
            index.append(cached["ref"])
            size+=cached["allocated"]
        else:
            index.append(pin(file))
            size+=allocated_size(file)
    assert size<CAP
    save(INDEX,index)
    save(MANIFEST,dict(base=BASE,policy=sha(POLICY),sources=sources(),index=sha(INDEX),
         files=len(index),full_executions=sum(full.values()),allocated=size,cleanup=pin(log),
         logical=sum(ref["bytes"] for ref in index),confirmed=pin(audit),jobs=entries,
         final_free=shutil.disk_usage(ASSET).free,snapshot=now().isoformat()))
    if prepared:
        check_path(PRESEALED)
        PRESEALED.unlink()


def verify():
    result=read(MANIFEST)
    assert result["policy"]==sha(POLICY) and result["index"]==sha(INDEX)
    assert result["sources"]==sources() and result["jobs"]==jobs()
    study=read(ROOT/"study.json")
    for ref in [*study["controls"],study["predecessor_plan"]]:
        open_pin(ref)
    rows=read(INDEX)
    assert len(rows)==result["files"]
    for ref in rows:
        assert open_pin(ref).stat().st_size==ref["bytes"]
    accounted=sum(row["receipt"] is not None for row in result["jobs"].values())
    print(result["files"],"verified files,",result["full_executions"],"FULL executions,",
          accounted,"drained Jobs,",len(result["jobs"])-accounted,"missing receipts")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("prepare","make","verify"))
    action=cli.parse_args().action
    if action=="prepare":
        prepare()
        raise SystemExit(0)
    if action=="make":
        make()
    verify()
