"""Restore the sealed native executables and the frozen REP-5 outside policy if missing."""
import os
from base import *

def binary(item,dest):
    if dest.exists():
        assert file_hash(dest)==item["raw"],dest
        return
    source=OUT/item["file"]
    assert file_hash(source)==item["gzip"]
    data=gzip.decompress(source.read_bytes())
    assert hashlib.sha256(data).hexdigest()==item["raw"]
    dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_suffix(".restoring");tmp.write_bytes(data);os.replace(tmp,dest)

def main():
    manifest=read(OUT/"archives.json")
    binary(manifest["worker"],EXE)
    binary(manifest["observer"],EXE.with_name("rep6b_observer.exe"))
    expected=read(OUT/"contract.json")["frozen_outside"]
    if not (OUTSIDE/"capacity.bin").exists():
        if OUTSIDE.exists() and any(OUTSIDE.iterdir()):raise ValueError("partial existing outside deployment")
        cp=deploy.initial()
        deploy.setup("R0",OUTSIDE,cp)
    assert file_hash(OUTSIDE/"capacity.bin")==expected and read(OUTSIDE/"capacity.json")["sha256"]==expected
    print(expected)
if __name__=="__main__":main()
