"""Verify fingerprints and Job shutdown, then reclaim only this study's scratch."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from runpy import run_path
import shutil

from tp8_build import ASSET, BASE, CAP, HERE, POLICY, Q, ROOT, S, START, now, open_pin, pin, read, save

START_FREE=198_623_547_392
MANIFEST,INDEX=HERE/"archive.json",HERE/"external-index.json.gz"
allocation=run_path(str(HERE.with_name("throughput-1.1")/"archive.py"))["allocated_size"]


def checked(path):
    assert path.is_relative_to(ROOT) and path.resolve(strict=True)==path
    assert not path.lstat().st_file_attributes & 0x400,path


def jobs():
    details={}
    for run in sorted(ROOT.glob("*/launch.json")):
        home=run.parent
        receipt,=(home/"jobs").glob("*.json")
        record=read(receipt)
        assert not record["active_after"],receipt
        resources=read(home/"resources.json")
        launch=read(run)
        result=home/"result.json"
        details[home.name]=dict(receipt=pin(receipt),launch=pin(run),resources=pin(home/"resources.json"),
              result=pin(result) if result.is_file() else None, cases=resources["cases"],expected=launch["cases"],
              exit=record["exit"],forced=record["forced"],cpu_s=record["cpu"],wall_s=record["stop"]-record["start"],
              peak_mib=record["peak_mb"],active_after=record["active_after"],
              min_free=min(row["free_bytes"] for row in record["samples"]),
              incremental_bytes_peak=max(row.get("tree_bytes",0) for row in record["samples"]))
    assert details
    return details


def cleanup():
    checked(ROOT)
    assert ROOT==ASSET.resolve(strict=True)/"experiment-logs/throughput-8"
    old=read(POLICY)["outside"]
    expected={"capacity.bin":old["combat"],"capacity.json":old["combat_metadata"]}
    replicas=[]
    for pool in ROOT.glob("*/tmp/native-pool"):
        for name,ref in expected.items():
            copy=pool/name
            if copy.is_file():
                checked(copy)
                original=pin(open_pin(ref))
                found=pin(copy)
                assert found["bytes"]==original["bytes"] and found["sha256"]==original["sha256"]
                replicas.append(dict(replica=found,original=original,allocated=allocation(copy)))
                copy.unlink()
    empty=[]
    for temp in ROOT.glob("*/tmp"):
        for path in sorted([temp,*temp.rglob("*")],key=lambda p:len(p.parts),reverse=True):
            checked(path)
            if path.is_dir() and not any(path.iterdir()):
                empty.append(path.relative_to(ROOT).as_posix())
                path.rmdir()
    target=ROOT/"cargo-target"
    cache=cache_files=0
    if target.exists():
        for name in ("native-q8-final","verifier-s8-final"):
            open_pin(read(ROOT/name/"artifact.json")["binary"])
        checked(target)
        for p in target.rglob("*"):
            checked(p)
            if p.is_file():
                cache+=allocation(p)
                cache_files+=1
        shutil.rmtree(target)
    return dict(replicas=replicas,empty=empty,cargo_target_files=cache_files,cargo_target_allocated=cache,
                allocated_removed=cache+sum(ref["allocated"] for ref in replicas))


def upstream(records):
    policy=read(POLICY)
    refs=[policy[k] for k in ("engine","jb","b40")]+list(policy["outside"].values())
    tp6=read(ROOT.with_name("throughput-6")/"study.json")
    refs+=list(tp6["upstream"].values())
    for source in ("ek","d"):
        refs.append(read(open_pin(tp6["upstream"][source]))["binary"])
    refs.extend([pin(Q),pin(S/"artifact.json"),read(Q)["binary"],read(S/"artifact.json")["binary"]])
    for row in records.values():
        if not row["result"]:
            continue
        result=read(open_pin(row["result"]))
        if "panel" in result:
            refs.extend((result["panel"],result["configuration"]["binary"],result["configuration"]["candidate"]))
        elif "plan" in result:
            launch=read(open_pin(result["plan"]))
            refs.extend(ref for k in ("collector","proof","boundary") if (ref:=launch.get(k)))
    return [pin(open_pin(r)) for r in {r["path"]:r for r in refs}.values()]


def published(receipts, index):
    by_path={entry["path"]:entry for entry in index}
    state={}
    for name,job in receipts.items():
        run=ROOT/name
        files={}
        for ledger in sorted(run.glob("lane-*.jsonl")):
            with ledger.open("rb") as stream:
                for line in stream:
                    assert line.endswith(b"\n"),ledger
                    ref=json.loads(line)["file"]
                    assert by_path[ref["path"]]==ref and ref["path"] not in files,ref
                    files[ref["path"]]=ref
        assert len(files)==job["cases"],name
        validation=run/"tp8-validated.json.gz"
        if validation.is_file():
            labels=read(validation)["rows"]
            assert len(labels)==job["cases"] and files=={r["file"]["path"]:r["file"] for r in labels}
            state[name]=dict(scope="battle",full=len(labels),manifest=pin(validation))
        elif job["result"] and (doc:=read(open_pin(job["result"]))).get("records") is not None:
            worlds=[r for r in doc["records"] if "file" in r]
            assert job["cases"]==doc["full"]==len(worlds) and files=={r["file"]["path"]:r["file"] for r in worlds}
            state[name]=dict(scope="natural",full=len(worlds),expected=doc["expected"],manifest=job["result"])
        else:
            state[name]=dict(scope="incomplete",published=job["cases"])
    return state


def seal():
    assert not MANIFEST.exists() and not INDEX.exists()
    receipts=jobs()
    clean=ROOT/"cleanup.json"
    if not clean.exists():
        save(clean,cleanup())
    index=[]
    allocated=full_bytes=0
    pending=[]
    for path in sorted(ROOT.rglob("*")):
        checked(path)
        if not path.is_file():
            continue
        actual=allocation(path)
        allocated+=actual
        ref=pin(path)
        index.append(ref)
        if path.name.endswith(".writing"):
            pending.append(ref)
        elif path.parent.name in receipts and path.match("p00-[0-9][0-9][0-9][0-9][0-9].json.gz"):
            full_bytes+=actual
        elif path.parent.name=="worlds" and path.name[:1].isdigit():
            full_bytes+=actual
    bound=allocated+read(clean)["allocated_removed"]
    assert bound<CAP,bound
    verified=published(receipts,index)
    refs=upstream(receipts)
    source_files=[*HERE.glob("*.py"),*HERE.glob("*.rs")]
    source_files+=[HERE.parents[1]/p for p in ("experiments/throughput-1.1/campaign.py","engine/ChanceRoute/native22.py","engine/OuterBuild/runtime20.py")]
    sources={p.relative_to(HERE.parents[1]).as_posix():sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest() for p in source_files}
    save(INDEX,index)
    end=now()
    save(MANIFEST,dict(base=BASE,policy=sha256(POLICY.read_bytes()).hexdigest(),source=sources,checkout_root=HERE.parents[1].name,
        index=sha256(INDEX.read_bytes()).hexdigest(),files=len(index),allocated=allocated,logical=sum(r["bytes"] for r in index),
        allocated_bound=bound,persisted_full_bytes=full_bytes,pending=pending,cleanup=pin(clean),jobs=receipts,
        publication=verified,upstream=refs,
        disk_start=START_FREE,disk_end=shutil.disk_usage(ASSET).free,elapsed_s=(end-START).total_seconds(),end=end.isoformat()))
    print(len(index),allocated,bound,"sealed",flush=True)


def verify():
    manifest=read(MANIFEST)
    assert manifest["index"]==sha256(INDEX.read_bytes()).hexdigest()
    assert manifest["policy"]==sha256(POLICY.read_bytes()).hexdigest()
    rows=read(INDEX)
    assert len(rows)==len({r["path"] for r in rows})==manifest["files"]
    for item in (*rows,*manifest["upstream"]):
        open_pin(item)
    for name,digest in manifest["source"].items():
        assert sha256((HERE.parents[1]/name).read_bytes().replace(b"\r\n",b"\n")).hexdigest()==digest
    print("verified",len(rows),"external files",flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("seal","verify"))
    if cli.parse_args().mode=="seal":
        seal()
    else:
        verify()
