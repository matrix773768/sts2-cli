"""Record actual allocation, Windows Job receipts and immutable evidence references."""
from argparse import ArgumentParser
from datetime import datetime
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from runpy import run_path
import shutil
from statistics import median, quantiles
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.with_name(name)) for name in ("throughput-1.2","throughput-1.1")]
from stability_entry import ASSET, POLICY, open_pin, pin, read, save, sha

ROOT=ASSET/"experiment-logs/throughput-3"
BASE="0037dea1da5d7682eed4cdb7ab27b19043b1d472"
START="2026-12-10T22:30:18+08:00"
START_FREE=203_103_117_312
INDEX=HERE/"external-index.json.gz"
MANIFEST=HERE/"archive.json"
prior=run_path(str(HERE.with_name("throughput-1.2")/"seal.py"))
allocated_size,ordinary=prior["allocated_size"],prior["ordinary"]


def inputs():
    refs={ref["path"]:ref for ref in prior["source_refs"]()}
    for name, files in {
        "throughput-1":["frozen-choice/selection.json", "holdout-panel/panel.json", "holdout-run/result.json"],
        "throughput-2":["selection.json", "build-v3b/artifact.json"],
    }.items():
        repo=HERE.with_name(name)
        index=repo/"external-index.json.gz"
        manifest=read(repo/"archive.json")
        assert sha(index)==manifest["index_sha256"] and sha(POLICY)==manifest["policy"]
        requested={f"experiment-logs/{name}/{file}" for file in files}
        refs.update({file["path"]:file for file in read(index) if file["path"] in requested})
        assert requested<=refs.keys()
    for ref in list(refs.values()):
        file=open_pin(ref)
        if file.name in ("selection.json","artifact.json"):
            obj=read(file)
            for field in ("binary","verifier"):
                if field in obj:
                    extra=obj[field]
                    open_pin(extra)
                    refs[extra["path"]]=extra
    binaries=read(ROOT/"fixed-a-first/result.json")["configuration"]
    for ref in binaries.values():
        open_pin(ref)
        refs[ref["path"]]=ref
    return sorted(refs.values(),key=lambda ref:ref["path"])


def build_pin():
    path=ROOT/"projector-v3/artifact.json"
    data=read(path)
    open_pin(data["binary"])
    source=ASSET.parent/data["source"]["path"]
    raw=source.read_bytes()
    expected=(data["source"]["bytes"],data["source"]["sha256"])
    assert expected in {(len(body),sha256(body).hexdigest()) for body in (raw,raw.replace(b"\r\n",b"\n"))}
    return pin(path)


def research_code():
    repo=HERE.parents[1]
    sources=[*HERE.glob("*.py"),HERE/"native/project.rs",HERE.with_name("throughput-1.1")/"campaign.py"]
    records=[]
    for path in sorted(sources):
        source=path.read_bytes().replace(b"\r\n",b"\n")
        records.append(dict(path=path.relative_to(repo).as_posix(),lf_bytes=len(source),lf_sha256=sha256(source).hexdigest()))
    return records


def receipts():
    jobs=[]
    baseline=read(ROOT/"fixed-a-first/result.json")["configuration"]
    for folder in sorted(ROOT.iterdir()):
        if not (folder/"launch.json").is_file():
            continue
        slip,=(folder/"jobs").glob("*.json")
        job=read(slip)
        assert job["active_after"]==0
        resources=read(folder/"resources.json")
        launch=read(folder/"launch.json")
        if job["exit"]==0:
            result=read(folder/"result.json")
            assert not job["forced"] and result["completed"]==launch["cases"]==resources["cases"]
            assert result["configuration"]==baseline,folder
        jobs.append(dict(job=folder.name,receipt=pin(slip),resources=pin(folder/"resources.json"),
                         mode=launch["arguments"][1],cases=resources["cases"],exit=job["exit"],forced=job["forced"],
                         job_cpu_s=job["cpu"],job_wall_s=job["stop"]-job["start"],peak_mib=job["peak_mb"],
                         min_free=min((s["free_bytes"] for s in job["samples"]),default=launch["free"]),
                         incremental_peak=max((s["tree_bytes"] for s in job["samples"]),default=0)))
    return jobs


def cleanup():
    root=ROOT.resolve(strict=True)
    assert root==ASSET.resolve(strict=True)/"experiment-logs/throughput-3"
    removed=[]
    for temp in root.glob("*/tmp"):
        ordinary(temp)
        for child in sorted([temp,*temp.rglob("*")],key=lambda path:len(path.parts),reverse=True):
            ordinary(child)
            assert child.resolve(strict=True)==child and child.is_relative_to(root)
            if child.is_dir() and not any(child.iterdir()):
                child.rmdir()
                removed.append(child.relative_to(root).as_posix())
    return removed


def make():
    jobs=receipts()
    audit=read(ROOT/"legacy-audit/results.json")
    assert {row["job"]:row["cases"] for row in audit["jobs"]}=={row["job"]:row["cases"] for row in jobs if row["exit"]==0}
    evidence={key:pin(ROOT/file) for key,file in {
        "choice":"selection.json", "production":"production-metrics.json", "capacity":"capacity-paired.json",
        "audit":"legacy-audit/results.json", "projection":"projection-probe.json",
        "storage":"compact-v1/results.json", "recovery":"recovery-v3/results.json",
    }.items()}
    study_folders={row["job"] for row in jobs}
    freed=cleanup()
    refs=[]
    allocated=proofs=0
    proof_logical,proof_physical=[],[]
    incomplete=[]
    for file in sorted(ROOT.rglob("*")):
        ordinary(file)
        if not file.is_file():
            continue
        ref=pin(file)
        refs.append(ref)
        occupied=allocated_size(file)
        allocated+=occupied
        match=file.parent.name in study_folders and file.parent.parent==ROOT
        if match and file.match("p[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9].json.gz"):
            proofs+=1
            proof_logical.append(ref["bytes"])
            proof_physical.append(occupied)
        if match and file.name.endswith(".writing"):
            incomplete.append(ref)
    assert allocated<3_000_000_000
    if all(job["exit"]==0 for job in jobs):
        assert proofs==sum(job["cases"] for job in jobs) and not incomplete
    save(INDEX,refs)
    start=datetime.fromisoformat(START)
    finish=datetime.now(start.tzinfo)
    def sizes(values):
        percentiles=quantiles(values,n=100,method="inclusive") if len(values)>1 else values*99
        return dict(total=sum(values),mean=sum(values)/len(values),p10=percentiles[9],median=median(values),p95=percentiles[94])
    save(MANIFEST,dict(base=BASE,policy=sha(POLICY),index_sha256=sha(INDEX),inputs=inputs(),projector=build_pin(),code=research_code(),evidence=evidence,
        files=len(refs),full_proofs=proofs,incomplete=incomplete,logical=sum(ref["bytes"] for ref in refs),allocated=allocated,
        start=START,finish=finish.isoformat(),wall_s=(finish-start).total_seconds(),
        runtime=dict(python=sys.version,packages={name:version(name) for name in ("numpy","orjson","torch")}),
        proof_storage=dict(gzip_bytes=sizes(proof_logical),allocated_bytes=sizes(proof_physical)),
        start_free=START_FREE,finish_free=shutil.disk_usage(ROOT).free,removed_empty_dirs=freed,jobs=jobs))


def verify():
    manifest=read(MANIFEST)
    assert sha(INDEX)==manifest["index_sha256"] and sha(POLICY)==manifest["policy"]
    assert inputs()==manifest["inputs"] and build_pin()==manifest["projector"] and receipts()==manifest["jobs"]
    assert research_code()==manifest["code"]
    refs=read(INDEX)
    assert len(refs)==manifest["files"]
    by_path={ref["path"]:ref for ref in refs}
    assert all(by_path.get(ref["path"])==ref for ref in manifest["evidence"].values())
    for ref in refs:
        assert open_pin(ref).stat().st_size==ref["bytes"]
    print(len(refs),"files;",manifest["full_proofs"],"FULL proofs;",len(manifest["jobs"]),"drained Jobs",flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("task",choices=("make","verify"))
    if cli.parse_args().task=="make":
        make()
    verify()
