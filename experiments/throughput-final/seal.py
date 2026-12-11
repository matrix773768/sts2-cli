"""Seal the read-only inputs and isolated final-review evidence. Never accepts a live Job."""
import argparse
from collections import Counter
from datetime import datetime, timezone, timedelta
import gzip
from pathlib import Path
import sys
from statistics import fmean

from common import Archive, ASSET, BASE, EXTERNAL, HERE, REPO, TP8, check_disk, read, sha, write
sys.path.insert(0,str(HERE.with_name("throughput-1.1")))
from archive import allocated_size
import orjson

INDEX=HERE/"external-index.json.gz"
MANIFEST=HERE/"archive.json"
CLEANUP=EXTERNAL/"cleanup.json"


def files(folder):
    for file in sorted(folder.rglob("*")):
        if file.lstat().st_file_attributes & 0x400:
            raise ValueError(f"unexpected reparse point {file}")
        if file.is_file():
            yield file


def reference(path):
    return dict(path=path.relative_to(ASSET).as_posix(),bytes=path.stat().st_size,sha256=sha(path.read_bytes()))


def jobs():
    output={}
    for folder in EXTERNAL.iterdir():
        if not folder.is_dir():
            continue
        receipts=list((folder/"jobs").glob("*.json"))
        assert len(receipts)==1,(folder,receipts)
        r=read(receipts[0])
        assert r["exit"]==r["active_after"]==0 and not r["forced"],folder
        output[folder.name]=dict(receipt=reference(receipts[0]),cpu_s=r["cpu"],wall_s=r["stop"]-r["start"],
            peak_mib=r["peak_mb"],active_after=r["active_after"],start=r["start"],end=r["stop"],
            free_min=min((s.get("free_bytes",s.get("disk_mb",0)*2**20) for s in r["samples"]),default=None))
    return output


def prepare():
    jobs()
    build=EXTERNAL/"build-01"
    target=build/"target"
    copy=read(build/"binary.json")["binary"]
    assert reference(build/"rep_final_diag.exe")==copy
    assert sha((target/"release/rep_final_diag.exe").read_bytes())==copy["sha256"]
    before=sum(allocated_size(f) for f in files(EXTERNAL))
    entries=list(files(target))
    write(CLEANUP,dict(path=target.relative_to(ASSET).as_posix(),copied=copy,files=len(entries),
        directories=sum(f.is_dir() for f in target.rglob("*")),allocated=sum(allocated_size(f) for f in entries),
        full_tree_before_cleanup=before,free=check_disk()))


def metrics():
    results=read(EXTERNAL/"audit-01/results.json")
    results["correction"]=read(EXTERNAL/"correction-01/correction.json")
    dense=read(EXTERNAL/"dense-01/measurements.json.gz")
    counts=Counter()
    for r in dense:
        counts.update({k:v for k,v in r["hits"].items() if k!="largest_score_difference"})
    results["dense"]=dict(menus=len({r["seed"] for r in dense}),n=len(dense),counts=dict(counts),
        max_fp32_delta=max(r["hits"].get("largest_score_difference",0) for r in dense),
        unique_entities_per_menu={seed:max(r["unique_menu_entities"] for r in dense if r["seed"]==seed)
                                  for seed in sorted({r["seed"] for r in dense})})
    runs=read(EXTERNAL/"joint-01/measurements.json.gz")
    order_counts=Counter()
    summary={}
    for mode in ("capture","ref","branch","host","joint","ref-end"):
        vals=[r for r in runs if r["mode"]==mode]
        assert len(vals)==120
        summary[mode]={k:fmean(v[k] for v in vals)/1e6 for k in
            ("collector_ns","host_ns","verifier_ns","wall_ns","hash_wall_ns","model_wall_ns")}
        if mode=="joint":
            for r in vals:
                order_counts.update({k:r[k] for k in ("actions","shorts","branch_orders","score_calls","roots")})
    results["joint_oracle"]=dict(n=120,stage_ms=summary,work=dict(order_counts))
    return results


def check_joint():
    # Independent legacy projection on every experimental native binary arm.
    sys.path.insert(0,str(HERE.with_name("throughput-8")))
    from tp8_validate import CORE, without_times
    rows=read(EXTERNAL/"joint-01/measurements.json.gz")
    for r in rows:
        blob=(EXTERNAL/"joint-01"/r["file"]).read_bytes()
        assert sha(blob)==r["sha256"] and len(blob)==r["bytes"]
        body=orjson.loads(gzip.decompress(blob))
        proof=without_times(body["proof"])
        assert proof["verified"] and not proof["invalid"] and proof["short_verified"]==r["shorts"]
        digest=sha(orjson.dumps({k:proof[k] for k in CORE},option=orjson.OPT_SORT_KEYS))
        assert digest==body["digest"]==r["target"]


def seal():
    job_index=jobs()
    assert not (EXTERNAL/"build-01/target").exists()
    cleanup=read(CLEANUP)
    check_joint()
    write(HERE/"results.json",metrics())
    refs=[]
    allocation=0
    for file in files(EXTERNAL):
        assert file.suffix not in (".writing",".partial"), file
        allocation+=allocated_size(file)
        refs.append(reference(file))
    write(INDEX,refs)
    evidence=sum(r["bytes"] for r in refs if r["path"].endswith(".json.gz"))
    # All retained files + disposed target, plus a conservative reserve for temporary
    # runtime weights, intermediate Cargo files and one in-progress write per lane.
    bound=allocation+cleanup["allocated"]+200_000_000
    assert bound<1_000_000_000
    inline={p.name:sha(p.read_bytes()) for p in sorted(HERE.iterdir()) if p.suffix in (".py",".rs")}
    sources={}
    for pin in read(HERE/"budget.json")["sources"]:
        sources[pin["path"]]=pin
    for pin in read(EXTERNAL/"audit-01/results.json")["historical_sources"]:
        sources[pin["path"]]=pin
    for ref in read(HERE.with_name("throughput-8")/"archive.json")["upstream"]:
        sources[ref["path"]]=ref
    original=Archive()
    for path in (TP8/"natural-approved/panel.json.gz",TP8/"native-q8-final/artifact.json",
                 TP8/"verifier-s8-final/artifact.json"):
        doc=original.get(path)
        if "binary" in doc and path.name=="artifact.json":
            ref=doc["binary"]
            sources[ref["path"]]=ref
            for frozen_file in doc["source"]:
                sources[frozen_file["path"]]=frozen_file
    sources.update(original.checked)
    for path in EXTERNAL.glob("*/sources.json.gz"):
        for pin in read(path):
            sources[pin["path"]]=pin
    for pin in sources.values():
        assert reference(ASSET/pin["path"])==pin
    write(HERE/"inputs.json.gz",list(sources.values()))
    paths=["budget.json","results.json","external-index.json.gz","inputs.json.gz"]
    write(MANIFEST,dict(base=BASE,sealed=datetime.now(timezone(timedelta(hours=8))).isoformat(),
        formal_policy=sha((REPO/"configs/rep-battle-official.json").read_bytes()),
        files=len(refs),upstream_files=len(sources),jobs=job_index,allocated=allocation,
        logical=sum(r["bytes"] for r in refs),gzip_including_indices=evidence,
        peak_allocated_allowance=bound,incremental_free_end=check_disk(),cleanup=cleanup,
        hashed_artifacts={p:sha((HERE/p).read_bytes()) for p in paths},code=inline))


def verify():
    archive=read(MANIFEST)
    for name,expected in (archive["code"]|archive["hashed_artifacts"]).items():
        assert sha((HERE/name).read_bytes())==expected,name
    assert archive["formal_policy"]==sha((REPO/"configs/rep-battle-official.json").read_bytes())
    for file in (INDEX,HERE/"inputs.json.gz"):
        rows=read(file)
        assert len({r["path"] for r in rows})==len(rows)
        for row in rows:
            assert reference(ASSET/row["path"])==row
    assert {r["path"] for r in read(INDEX)}=={p.relative_to(ASSET).as_posix() for p in files(EXTERNAL)}
    assert archive["jobs"]==jobs()
    print(f"verified {archive['files']} final files, {archive['upstream_files']} frozen assets, {len(archive['jobs'])} drained Jobs")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("prepare-cleanup","seal","verify"))
    args=cli.parse_args()
    {"prepare-cleanup":prepare,"seal":seal,"verify":verify}[args.action]()
