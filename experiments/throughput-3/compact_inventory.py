"""Offline lossless experiment with a content-addressed base and execution deltas."""
from argparse import ArgumentParser
from collections import defaultdict
import gzip
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from struct import pack
from time import perf_counter, process_time

from recovery import ASSET, HERE, ROOT, verify_file, p, save
from stability_entry import read

_archive=run_path(str(HERE.with_name("throughput-1.1")/"archive.py"))
allocated_size=_archive["allocated_size"]


def differences(base, current, path, changes):
    if type(base)==type(current):
        if type(base) is dict and tuple(base)==tuple(current):
            for key, value in base.items():
                differences(value,current[key],(*path,key),changes)
            return
        if type(base) is list and len(base)==len(current):
            for i,(a,b) in enumerate(zip(base,current,strict=True)):
                differences(a,b,(*path,i),changes)
            return
        if type(base) is float:
            if pack("<d",base)==pack("<d",current):
                return
        elif type(base) not in (dict,list) and base==current:
            return
    changes.append([list(path),current])


def restore(raw, changes):
    state=p.orjson.loads(raw)
    for path,value in changes:
        if not path:
            state=value
            continue
        slot=state
        for key in path[:-1]:
            slot=slot[key]
        slot[path[-1]]=value
    return state


def encoded(value):
    return gzip.compress(p.orjson.dumps(value),compresslevel=1,mtime=0)


def run(out, inputs, shard_size=32):
    assert inputs and 1<=shard_size<=128
    out.mkdir(parents=True,exist_ok=False)
    bases=out/"objects"
    bases.mkdir()
    old_paths=defaultdict(list)
    for folder in inputs:
        for path in sorted(folder.glob("p00-*.json.gz")):
            old_paths[path.name].append(path)
    assert old_paths and {len(paths) for paths in old_paths.values()}=={len(inputs)}
    wall,cpu=perf_counter(),process_time()
    legacy_bytes=legacy_alloc=changes_total=rebuild_count=0
    overlay=[]
    indexing=[]
    for case, bundle in sorted(old_paths.items()):
        first=bundle[0].read_bytes()
        base_raw=gzip.decompress(first)
        base,meta=verify_file(bundle[0])
        body_sha=meta["sha256"]
        base_file=bases/(body_sha+".json.gz")
        if not base_file.exists():
            base_file.write_bytes(first)
        for path in bundle:
            current,file=verify_file(path,base["digest"])
            legacy_bytes+=file["bytes"]
            legacy_alloc+=allocated_size(path)
            changes=[]
            differences(base,current,(),changes)
            changes_total+=len(changes)
            overlay.append(dict(base=body_sha,expected=sha256(p.orjson.dumps(current)).hexdigest(),
                                origin=file,case=case,source_job=path.parent.name,changes=changes))
            if len(overlay)==shard_size:
                name=f"executions-{len(indexing):04}.json.gz"
                (out/name).write_bytes(encoded(overlay))
                indexing.append(name)
                overlay=[]
    if overlay:
        name=f"executions-{len(indexing):04}.json.gz"
        (out/name).write_bytes(encoded(overlay))
        indexing.append(name)
    save(out/"format.json",dict(schema="sts2.full-delta.1",base_codec="legacy gzip",shard_codec="gzip",index=indexing))
    encode_wall=perf_counter()-wall
    encode_cpu=process_time()-cpu
    wall,cpu=perf_counter(),process_time()
    for shard in indexing:
        for entry in read(out/shard):
            base=(bases/(entry["base"]+".json.gz")).read_bytes()
            assert sha256(base).hexdigest()==entry["base"]
            restored=restore(gzip.decompress(base),entry["changes"])
            target=ASSET/entry["origin"]["path"]
            expected,ref=verify_file(target)
            assert ref==entry["origin"]
            old_bytes=gzip.decompress(target.read_bytes())
            new_bytes=p.orjson.dumps(restored)
            assert new_bytes==old_bytes==p.orjson.dumps(expected) and sha256(new_bytes).hexdigest()==entry["expected"]
            rebuild_count+=1
    assert rebuild_count==len(inputs)*len(old_paths)
    files=[path for path in sorted(out.rglob("*")) if path.is_file()]
    save(out/"results.json",dict(cases=len(old_paths),executions=rebuild_count,changes=changes_total,
         legacy_logical=legacy_bytes,legacy_allocated=legacy_alloc,new_logical=sum(p.stat().st_size for p in files),
         new_allocated=sum(allocated_size(p) for p in files),shards=len(indexing),base_objects=len(list(bases.iterdir())),
         creation_wall=encode_wall,creation_cpu=encode_cpu,verify_wall=perf_counter()-wall,verify_cpu=process_time()-cpu))
    print(f"{rebuild_count} legacy records reconstructed byte for byte",flush=True)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("inputs",nargs="+")
    args=parser.parse_args()
    for name in [args.name,*args.inputs]:
        assert name.isascii() and name.replace("-", "").isalnum()
    run(ROOT/args.name,[ROOT/name for name in args.inputs])
