"""Reclaim only owned scratch files and seal the verified experimental evidence."""
from argparse import ArgumentParser
from datetime import datetime
from hashlib import sha256
from runpy import run_path
import shutil

from tp71_build import ASSET,HERE,OLD,ROOT,now,open_pin,pin,read,save
from tp6_config import POLICY,sha

BASE="586d7fd17fbfa2cfdf4199945e34ec9387f95ae4"
START=datetime.fromisoformat("2026-12-11T17:01:19+08:00")
INITIAL_FREE=199_084_445_696
LIMIT=1_500_000_000
MANIFEST,INDEX=HERE/"archive.json", HERE/"external-index.json.gz"
allocation=run_path(str(HERE.with_name("throughput-1.1")/"archive.py"))["allocated_size"]


def checked(path):
    assert path.is_relative_to(ROOT) and path.resolve(strict=True)==path
    assert not path.lstat().st_file_attributes & 0x400,path


def receipt(folder):
    path,=(folder/"jobs").glob("*.json")
    row=read(path)
    assert not row["exit"] and not row["forced"] and row["active_after"]==0,folder
    counts=read(folder/"resources.json")
    assert counts["cases"]==read(folder/"result.json")["completed"]
    return dict(receipt=pin(path),resources=pin(folder/"resources.json"),cases=counts["cases"],
        cpu_s=row["cpu"],wall_s=row["stop"]-row["start"],peak_mib=row["peak_mb"],
        min_free=min(s["free_bytes"] for s in row["samples"]),incremental_ledger_peak=max(s["tree_bytes"] for s in row["samples"]),
        active_after=row["active_after"])


def reclaim(folders, candidate):
    checked(ROOT)
    assert ROOT==ASSET.resolve(strict=True)/"experiment-logs/throughput-7.1"
    open_pin(read(candidate)["binary"])
    policy=read(POLICY)["outside"]
    expected={"capacity.bin":policy["combat"],"capacity.json":policy["combat_metadata"]}
    replicas,empty=[],[]
    for run in folders:
        for name,ref in expected.items():
            source=open_pin(ref)
            replica=run/"tmp"/"native-pool"/name
            if not replica.exists():
                continue
            checked(replica)
            entry=pin(replica)
            assert entry["sha256"]==ref["sha256"] and entry["bytes"]==source.stat().st_size
            replicas.append(dict(file=entry, original=pin(source),allocated=allocation(replica)))
            replica.unlink()
        tmp=run/"tmp"
        if not tmp.is_dir():
            continue
        for sub in sorted([tmp,*tmp.rglob("*")],key=lambda f:len(f.parts),reverse=True):
            checked(sub)
            if sub.is_dir() and not any(sub.iterdir()):
                empty.append(sub.relative_to(ROOT).as_posix())
                sub.rmdir()
    cache=ROOT/"cargo-target"
    cache_size=cache_files=0
    if cache.exists():
        checked(cache)
        for child in cache.rglob("*"):
            checked(child)
            if child.is_file():
                cache_size+=allocation(child)
                cache_files+=1
        shutil.rmtree(cache)
    return dict(replicas=replicas,empty=empty,cache=cache.name,cache_files=cache_files,cache_allocated=cache_size,
                allocated_removed=cache_size+sum(row["allocated"] for row in replicas))


def upstream(candidate, jobs, summary):
    identity=read(POLICY)
    old=read(OLD/"study.json")
    assert old["policy"]==sha(POLICY)
    refs=[identity[k] for k in ("engine","jb","b40")]+list(identity["outside"].values())
    refs+=list(old["upstream"].values())
    for key in ("ek","d"):
        refs.append(read(open_pin(old["upstream"][key]))["binary"])
    fresh=read(candidate)
    assert fresh["parent"]==read(OLD/"frozen-plan.json")["candidate"]
    previous=read(open_pin(fresh["parent"]))
    refs.extend([fresh["parent"],fresh["binary"],previous["binary"],*fresh["source"]])
    refs.extend(read(ROOT/name/"result.json")["panel"] for name in jobs)
    refs.append(read(open_pin(summary["historical"]))["old_audit"])
    for ref in summary["validations"]:
        refs.extend(read(open_pin(row["verified"]))["baseline"] for row in read(open_pin(ref))["jobs"].values())
    return [pin(open_pin(r)) for r in {ref["path"]:ref for ref in refs}.values()]


def seal(build):
    assert not (MANIFEST.exists() or INDEX.exists())
    folders=sorted(path for path in ROOT.iterdir() if (path/"launch.json").exists())
    jobs={folder.name:receipt(folder) for folder in folders}
    summary=read(ROOT/"study-summary.json")
    validated={name:row["full_semantic_equal"] for ref in summary["validations"]
               for name,row in read(open_pin(ref))["jobs"].items()}
    assert validated=={name:j["cases"] for name,j in jobs.items()}
    references=upstream(ROOT/build/"artifact.json",jobs,summary)
    cleanup=ROOT/"cleanup.json"
    if not cleanup.exists():
        save(cleanup,reclaim(folders,ROOT/build/"artifact.json"))
    index=[]
    allocated=evidence=full=0
    for path in sorted(ROOT.rglob("*")):
        checked(path)
        if not path.is_file():
            continue
        assert not path.name.endswith(".writing"),path
        actual=allocation(path)
        allocated+=actual
        index.append(pin(path))
        if path.parent.name in jobs and path.match("p00-[0-9][0-9][0-9][0-9][0-9].json.gz"):
            evidence+=actual
            full+=1
    peak_bound=allocated+read(cleanup)["allocated_removed"]
    assert full==sum(validated.values()) and peak_bound<LIMIT,(full,peak_bound)
    save(INDEX,index)
    files=[*HERE.glob("*.py"),*HERE.glob("*.rs"),HERE.parent/"throughput-1.1"/"campaign.py"]
    sources={p.relative_to(HERE.parents[1]).as_posix():sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest() for p in sorted(files)}
    end=now()
    save(MANIFEST,dict(base=BASE,policy=sha(POLICY),sources=sources,index=sha(INDEX),files=len(index),upstream=references,
         allocated=allocated,allocated_peak_upper_bound=peak_bound,logical=sum(row["bytes"] for row in index),
         evidence_allocated=evidence,full=full,jobs=jobs,summary=pin(ROOT/"study-summary.json"),cleanup=pin(cleanup),
         disk_start=INITIAL_FREE,disk_end=shutil.disk_usage(ASSET).free,elapsed_s=(end-START).total_seconds(),end=end.isoformat()))
    print(full,len(index),allocated,peak_bound,flush=True)


def verify():
    manifest=read(MANIFEST)
    assert sha(INDEX)==manifest["index"] and sha(POLICY)==manifest["policy"]
    refs=read(INDEX)
    assert len(refs)==manifest["files"] and len({row["path"] for row in refs})==len(refs)
    for ref in (*manifest["upstream"], *refs):
        open_pin(ref)
    for source,fingerprint in manifest["sources"].items():
        assert sha256((HERE.parents[1]/source).read_bytes().replace(b"\r\n",b"\n")).hexdigest()==fingerprint
    print("verified",len(refs),"external files",flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","verify"))
    cli.add_argument("--build",default="native-v3")
    args=cli.parse_args()
    assert args.build.isascii() and args.build.replace("-", "").isalnum()
    seal(args.build) if args.action=="seal" else verify()
