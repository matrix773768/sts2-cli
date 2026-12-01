"""Create a new working copy of an accepted arm at the common boundary or smoke endpoint."""
import argparse
import gzip
import hashlib
import os
import tempfile
from deploy import *
def restore(arm,role,dest):
    dest=dest.resolve()
    if dest.exists() or not dest.is_relative_to(WORK.resolve()):raise ValueError("choose an unused path within rep6-work")
    manifest=read(OUT/"checkpoints.json")
    def unpack(p,entry,target):
        if file_hash(p)!=entry["archive"]:raise ValueError("compressed digest")
        raw=gzip.decompress(p.read_bytes())
        if hashlib.sha256(raw).hexdigest()!=entry["sha256"]:raise ValueError("uncompressed digest")
        target.write_bytes(raw)
    if not EXE.exists():
        EXE.parent.mkdir(parents=True,exist_ok=True)
        unpack(OUT/"worker.exe.gz",manifest["worker"],EXE)
    if file_hash(EXE)!=manifest["worker"]["sha256"]:raise ValueError("different native worker")
    dest.parent.mkdir(parents=True,exist_ok=True)
    pending=Path(tempfile.mkdtemp(dir=dest.parent,prefix="restoring-"))
    entries=manifest["arm"][arm]
    for name,key in (("latest",role),("start","start"),("best",entries["best_alias"])):
        unpack(OUT/arm/(key+".pt.gz"),entries[key],pending/(name+".pt"))
    save(pending/"parent.json",dict(arm=arm,role=role,sha256=entries[role]["sha256"]))
    os.rename(pending,dest)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("arm",choices=("R0","R1","R2","R3"))
    p.add_argument("role",choices=("start","interrupt","latest"))
    p.add_argument("destination",type=Path)
    a=p.parse_args();restore(a.arm,a.role,a.destination)
