"""Index verified out-of-tree evidence and reclaim only this run's replicas."""
from argparse import ArgumentParser
from hashlib import sha256
from runpy import run_path
import shutil

from tp5_config import ASSET, BASE, CAP, HERE, POLICY, ROOT, START, now, open_pin, pin, read, save, sha
from pipeline import p

tools=run_path(str(HERE.with_name("throughput-1.2")/"seal.py"))
allocated_size,ordinary=tools["allocated_size"],tools["ordinary"]
ARCHIVE=HERE/"archive.json"
INDEX=HERE/"external-index.json.gz"


def checked(path):
    ordinary(path)
    assert path.resolve(strict=True)==path and path.is_relative_to(ROOT),path


def reclaim():
    assert ROOT.resolve(strict=True)==ASSET.resolve(strict=True)/"experiment-logs/throughput-5"
    copies=[]
    empty=[]
    expected={name:sha(p.native.W/name) for name in ("capacity.json","capacity.bin")}
    places=list(ROOT.glob("*/tmp/native-pool"))
    places.extend(folder for job in ROOT.glob("faults-*") for folder in (job/"reverse",job/"exit") if folder.is_dir())
    for folder in places:
        checked(folder)
        for name,fingerprint in expected.items():
            duplicate=folder/name
            if duplicate.is_file():
                checked(duplicate)
                assert sha(duplicate)==fingerprint,duplicate
                copies.append(dict(path=duplicate.relative_to(ROOT).as_posix(),allocated=allocated_size(duplicate),
                                   sha256=fingerprint))
                duplicate.unlink()
    for temp in ROOT.glob("*/tmp"):
        for node in sorted([temp,*temp.rglob("*")],key=lambda path:len(path.parts),reverse=True):
            checked(node)
            if node.is_dir() and not any(node.iterdir()):
                empty.append(node.relative_to(ROOT).as_posix())
                node.rmdir()
    return dict(copies=copies,empty=empty)


def jobs():
    records={}
    for path in sorted(ROOT.glob("*/launch.json")):
        area=path.parent
        receipt,=(area/"jobs").glob("*.json")
        data=read(receipt)
        launch=read(path)
        assert data["active_after"]==0,receipt
        cases=0
        if "cases" in launch and not data["exit"]:
            cases=read(area/"result.json")["completed"]
            assert cases==launch["cases"]==read(area/"resources.json")["cases"]
        records[area.name]=dict(launch=pin(path),receipt=pin(receipt),cases=cases,exit=data["exit"],
            forced=data["forced"],wall_s=data["stop"]-data["start"],cpu_s=data["cpu"],peak_mib=data["peak_mb"],
            min_free=min((s["free_bytes"] for s in data["samples"]),default=launch["free"]),
            peak_counted=max((s.get("tree_bytes",0) for s in data["samples"]),default=0))
    return records


def inputs():
    study=read(ROOT/"study.json")
    assert study["base"]==BASE and study["policy"]==sha(POLICY)
    candidates=list(study["upstream"].values())
    for key in ("ek","d","pool"):
        candidates.append(read(open_pin(study["upstream"][key]))["binary"])
    policy=read(POLICY)
    candidates.extend([policy[k] for k in ("jb","b40","engine")]+list(policy["outside"].values()))
    for row in jobs():
        folder=ROOT/row
        if (folder/"resources.json").exists() and (folder/"result.json").exists():
            candidates.append(read(folder/"result.json")["panel"])
    canonical={}
    for ref in candidates:
        file=open_pin(ref)
        size=file.stat().st_size
        assert size==ref.get("bytes",ref.get("size",size)),file
        norm=dict(path=ref["path"],sha256=ref["sha256"],bytes=size)
        assert canonical.setdefault(ref["path"],norm)==norm
    return list(canonical.values())


def sources():
    repo=HERE.parents[1]
    files=[*HERE.glob("*.py"),HERE.with_name("throughput-1.1")/"campaign.py",
           repo/"engine/ChanceRoute/native22.py"]
    return {file.relative_to(repo).as_posix():sha256(file.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
            for file in sorted(files)}


def make():
    records=jobs()
    frozen=inputs()
    audit,=ROOT.glob("legacy-audit*/results.json")
    counted={name:record["cases"] for name,record in records.items() if record["cases"]}
    assert {row["job"]:row["cases"] for row in read(audit)["jobs"]}==counted
    reclaimed=ROOT/"cleanup.json"
    if not reclaimed.exists():
        save(reclaimed,reclaim())
    index=[]
    size=evidence=full=0
    uncommitted=[]
    for path in sorted(ROOT.rglob("*")):
        checked(path)
        if not path.is_file():
            continue
        reference=pin(path)
        index.append(reference)
        bytes_=allocated_size(path)
        size+=bytes_
        if path.match("p[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9].json.gz") and path.parent.name in counted:
            full+=1
            evidence+=bytes_
        if path.name.endswith(".writing"):
            uncommitted.append(reference)
    assert size<CAP and full==sum(counted.values())
    end=now()
    save(INDEX,index)
    save(ARCHIVE,dict(base=BASE,policy=sha(POLICY),upstream=frozen,sources=sources(),index=sha(INDEX),
         files=len(index),allocated=size,logical=sum(row["bytes"] for row in index),cases=full,
         evidence_allocated=evidence,jobs=records,cleanup=pin(reclaimed),audit=pin(audit),staged=uncommitted,
         end=end.isoformat(),elapsed_s=(end-START).total_seconds(),final_free=shutil.disk_usage(ASSET).free))


def verify():
    archive=read(ARCHIVE)
    assert archive["index"]==sha(INDEX) and archive["policy"]==sha(POLICY)
    assert archive["sources"]==sources() and archive["upstream"]==inputs() and archive["jobs"]==jobs()
    refs=read(INDEX)
    assert len(refs)==archive["files"]
    for ref in refs:
        assert open_pin(ref).stat().st_size==ref["bytes"]
    print(len(refs),"verified files;",archive["cases"],"FULL executions;",len(archive["jobs"]),"drained Jobs",flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("task",choices=("seal","verify"))
    if cli.parse_args().task=="seal":
        make()
    verify()
