"""Publish immutable cache segments and read selected episode frames across releases."""
import sqlite3
import os
import mmap
from contextlib import ExitStack,closing,contextmanager
from scale_config import *

INDEX=CACHE/"index.json"
def readonly(path):
    return sqlite3.connect(f"file:{path.as_posix()}?mode=ro&immutable=1",uri=True)

def snapshot():
    pins=dict(library=OLD_LEDGER["input_manifest"]["sha256"],encoder=OLD_LEDGER["independent_native"]["sha256"],
              weights=PIN["weights"]["sha256"])
    if INDEX.exists():
        index=js(INDEX)
        assert index["format"]=="r3-public-witness/1" and all(index[k]==v for k,v in pins.items())
        return index
    return dict(format="r3-public-witness/1",segments=[],**pins,
                legacy={p:assets.entry(old_ref(OLD_CACHE/(p+".bin"))) for p in ("learning","validation")})


@contextmanager
def publisher():
    # Lock the publication step only. The OS releases the lock if a writer exits.
    with (CACHE/"publish.lock").open("a+b") as lock:
        if not lock.tell():lock.write(b"0");lock.flush()
        lock.seek(0)
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(lock.fileno(),msvcrt.LK_LOCK,1)
        else:
            import fcntl
            fcntl.flock(lock,fcntl.LOCK_EX)
        try:yield
        finally:
            lock.seek(0)
            if os.name=="nt":msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(lock,fcntl.LOCK_UN)


def seal():
    frozen=RUN/"input-index.json"
    with publisher():
        if frozen.exists():
            for ref in js(frozen)["segments"]:assets.verify(ref)
            return
        build=js(RUN/"cache-build.json")
        previous=snapshot()
        entry=build["source"]
        temp=assets.resolve(entry["path"])
        dest=CACHE/("segment-"+entry["sha256"]+".sqlite")
        source=temp if temp.exists() else dest
        assert source.stat().st_size==entry["size"] and assets.sha(source)==entry["sha256"]
        with closing(readonly(source)) as db:
            assert db.execute("pragma quick_check").fetchall()==[("ok",)]
            count=db.execute("select count(*) from frame").fetchone()[0]
        if count:
            if not dest.exists():source.replace(dest)
            ref=assets.entry(dest)
            assert ref["sha256"]==entry["sha256"]
            if ref not in previous["segments"]:previous["segments"].append(ref)
            build["source"]=ref
        # An all-hit build may leave a private zero-frame staging DB; it never becomes a cache segment.
        save(INDEX,previous)
        save(RUN/"cache-build.json",build)
        save(frozen,previous)


class Frames:
    def __init__(self,index):
        self.resources=ExitStack()
        self.databases=[]
        for ref in index["segments"]:
            db=readonly(assets.verify(ref))
            self.resources.callback(db.close)
            self.databases.append(db)
        self.legacy={}
        for part,ref in index["legacy"].items():
            f=self.resources.enter_context(assets.verify(ref).open("rb"))
            self.legacy[part]=self.resources.enter_context(mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ))

    def read(self,episode,ordinal):
        for db in self.databases:
            row=db.execute("select ref,off,size,raw from frame where ep=? and ordinal=?",(episode,ordinal)).fetchone()
            if row is not None:
                part,off,size,raw=row
                if part is not None:raw=self.legacy[part][off:off+size]
                assert len(raw)==size
                return raw
        raise KeyError((episode,ordinal))

    def close(self):self.resources.close()


if __name__=="__main__":seal()
