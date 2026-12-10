"""Seal new evidence, clean verified research intermediates, and verify the index."""
from argparse import ArgumentParser
from collections import Counter
import ctypes
from hashlib import sha256
import msvcrt
from runpy import run_path
import shutil

from state import ASSET, BASE, CAP, HERE, POLICY, ROOT, START, now, open_pin, pin, read, save, sha
from pipeline import p

utility=run_path(str(HERE.with_name("throughput-1.2")/"seal.py"))
allocated_size,ordinary=utility["allocated_size"],utility["ordinary"]
INDEX=HERE/"external-index.json.gz"
ARCHIVE=HERE/"archive.json"


def checked(path,root):
    ordinary(path)
    assert path.resolve(strict=True)==path and path.is_relative_to(root),path


def allocation(path):
    class Standard(ctypes.Structure):
        _fields_=[("allocated",ctypes.c_int64),("eof",ctypes.c_int64),("links",ctypes.c_uint32),
                  ("pending",ctypes.c_ubyte),("directory",ctypes.c_ubyte)]
    query=ctypes.windll.kernel32.GetFileInformationByHandleEx
    query.argtypes=(ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_uint32)
    query.restype=ctypes.c_int
    result=Standard()
    with path.open("rb") as stream:
        if not query(msvcrt.get_osfhandle(stream.fileno()),1,ctypes.byref(result),ctypes.sizeof(result)):
            raise ctypes.WinError()
    assert not result.directory
    return result.allocated,result.links


def jobs():
    records=[]
    for area in sorted(ROOT.iterdir()):
        if not (area/"launch.json").is_file():
            continue
        slips=list((area/"jobs").glob("*.json"))
        assert len(slips)==1,area
        slip=read(slips[0])
        assert slip["active_after"]==0,area
        launch=read(area/"launch.json")
        cases=0
        if slip["exit"]==0 and "cases" in launch:
            cases=read(area/"result.json")["completed"]
            assert cases==launch["cases"]==read(area/"resources.json")["cases"]
        records.append(dict(name=area.name,receipt=pin(slips[0]),launch=pin(area/"launch.json"),
             cpu_s=slip["cpu"],wall_s=slip["stop"]-slip["start"],exit=slip["exit"],forced=slip["forced"],
             peak_mib=slip["peak_mb"],cases=cases,min_free=min((row["free_bytes"] for row in slip["samples"]),default=launch["free"]),
             observed_tree_bytes=max((row.get("tree_bytes",0) for row in slip["samples"]),default=0)))
    return records


def cleanup():
    root=ROOT.resolve(strict=True)
    assert root==ASSET.resolve(strict=True)/"experiment-logs/throughput-4"
    free_before=shutil.disk_usage(ASSET).free
    removed=[]
    cache=root/"cargo-target"
    if cache.is_dir():
        checked(cache,root)
        files=list(cache.rglob("*"))
        for path in files:
            checked(path,root)
        observed=Counter()
        representatives={}
        logical=0
        for path in files:
            if path.is_file():
                stats=path.stat()
                key=(stats.st_dev,stats.st_ino) if stats.st_ino else path
                logical+=stats.st_size
                observed[key]+=1
                representatives[key]=path
        allocated=shared=0
        for key,path in representatives.items():
            size,links=allocation(path)
            if observed[key]==links:
                allocated+=size
            else:
                shared+=size
        removed.append(dict(path=cache.name,logical=logical,allocated=allocated,linked_outside=shared))
        shutil.rmtree(cache)
    duplicates={name:sha(p.native.W/name) for name in ("capacity.bin","capacity.json")}
    empty=[]
    for scratch in root.glob("*/tmp"):
        checked(scratch,root)
        engines=[scratch/"native-pool",scratch/"natural-native-pool"]
        if scratch.parent.name.startswith(("pool-faults-","linked-fault-")):
            engines.extend(d for d in scratch.iterdir() if (d/"stderr.log").is_file())
        for directory in engines:
            for name,digest in duplicates.items():
                path=directory/name
                if not path.is_file():
                    continue
                checked(path,root)
                assert sha(path)==digest
                removed.append(dict(path=path.relative_to(root).as_posix(),logical=path.stat().st_size,allocated=allocated_size(path)))
                path.unlink()
        for path in sorted([scratch,*scratch.rglob("*")],key=lambda p:len(p.parts),reverse=True):
            checked(path,root)
            if path.is_dir() and not any(path.iterdir()):
                empty.append(path.relative_to(root).as_posix())
                path.rmdir()
    return dict(removed=removed,empty=empty,time=now().isoformat(),free_before=free_before,
                free_after=shutil.disk_usage(ASSET).free)


def inputs():
    study=read(ROOT/"study.json")
    assert study["base"]==BASE and sha(POLICY)==study["policy"]
    pins=[study["ek_manifest"],study["d_manifest"],*study["assets"].values()]
    frozen=read(POLICY)
    pins.extend(frozen[name] for name in ("jb","b40","engine"))
    pins.extend(frozen["outside"].values())
    pins.extend(read(ROOT/job/"result.json")["panel"] for job in ("fixed-baseline","confirm-a","capacity-a"))
    natural=read(ROOT/"natural-v1/result.json")
    pins.extend(natural[key] for key in ("independent_proof","boundary"))
    pins.extend(row["history"] for row in natural["cases"])
    distinct={}
    for ref in pins:
        path=open_pin(ref)
        size=path.stat().st_size
        assert size==ref.get("bytes",ref.get("size",size)),path
        canonical=dict(path=ref["path"],sha256=ref["sha256"],bytes=size)
        assert distinct.setdefault(ref["path"],canonical)==canonical,path
    return list(distinct.values())


def sources():
    repo=HERE.parents[1]
    paths=[*HERE.glob("*.py"),*HERE.glob("native/*.rs"),HERE.with_name("throughput-1.1")/"campaign.py",
           HERE.with_name("throughput-2")/"metrics.py"]
    return [{"path":p.relative_to(repo).as_posix(),"sha256_lf":sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()}
            for p in sorted(paths)]


def make():
    rows=jobs()
    frozen_inputs=inputs()
    audit=ROOT/"legacy-audit/results.json"
    audited={row["job"]:row["cases"] for row in read(audit)["jobs"]}
    assert audited=={row["name"]:row["cases"] for row in rows if row["cases"]}
    clean=ROOT/"cleanup.json"
    if not clean.exists():
        save(clean,cleanup())
    files=[]
    allocated=0
    proof_storage=[]
    incomplete=[]
    for path in sorted(ROOT.rglob("*")):
        ordinary(path)
        if not path.is_file():
            continue
        ref=pin(path)
        files.append(ref)
        occupied=allocated_size(path)
        allocated+=occupied
        if path.match("p[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9].json.gz"):
            proof_storage.append(occupied)
        if path.name.endswith(".writing"):
            incomplete.append(ref)
    assert allocated<CAP
    full_cases=sum(j["cases"] for j in rows)
    assert len(proof_storage)==full_cases
    save(INDEX,files)
    end=now()
    save(ARCHIVE,dict(policy=sha(POLICY),base=BASE,index_sha256=sha(INDEX),files=len(files),
         logical=sum(ref["bytes"] for ref in files),allocated=allocated,inputs=frozen_inputs,sources=sources(),jobs=rows,
         evidence_files=len(proof_storage),full_cases=full_cases,evidence_allocated=sum(proof_storage),incomplete=incomplete,
         audit=pin(audit),cleanup=pin(clean),elapsed_s=(end-START).total_seconds(),finish=end.isoformat(),
         finish_free=shutil.disk_usage(ASSET).free))


def verify():
    result=read(ARCHIVE)
    assert result["policy"]==sha(POLICY) and result["index_sha256"]==sha(INDEX)
    assert result["inputs"]==inputs() and result["sources"]==sources() and result["jobs"]==jobs()
    refs=read(INDEX)
    assert len(refs)==result["files"]
    for ref in refs:
        assert open_pin(ref).stat().st_size==ref["bytes"]
    print(len(refs),"verified files;",result["full_cases"],"published FULL records;",len(result["jobs"]),"drained Jobs",flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("task",choices=("make","verify"))
    if cli.parse_args().task=="make":
        make()
    verify()
