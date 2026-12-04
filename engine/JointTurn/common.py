"""REP-12D experiment paths and frozen runtime imports."""
import os,sys,time,json,hashlib,ctypes as ct,subprocess,threading,multiprocessing,gzip
from pathlib import Path
from datetime import datetime
from ctypes import wintypes as wt
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
ASSET=REPO.parent/"sts2-assets"
OUT=REPO/"experiments/m1-rep-12d"
RAW=ASSET/"experiment-logs/rep12d-v1"
BUILD=ASSET/"engine-builds/rep12d-v1"
MODEL=ASSET/"checkpoints/rep12d-v1"
START=datetime.fromisoformat("2026-12-04T14:52:00+08:00").timestamp()
END=START+9000
RESERVE=END-1800
EXE=BUILD/"target/release/rep12d.exe"
for p in [OUT,RAW,MODEL]:p.mkdir(parents=True,exist_ok=True)
def read(p):
    b=p.read_bytes()
    return json.loads(gzip.decompress(b) if p.suffix==".gz" else b)
def write(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    from threading import get_ident
    t=p.with_name(p.name+f".{os.getpid()}.{get_ident()}.partial")
    b=json.dumps(obj,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    t.write_bytes(gzip.compress(b,1) if p.suffix==".gz" else b)
    os.replace(t,p)
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()
def bindings(p):
    return dict(path=p.relative_to(ASSET).as_posix(),sha256=sha(p),bytes=p.stat().st_size)
def attach_runtime():
    for directory in ("BoundaryProbe","ComboNight"):sys.path.insert(0,str(HERE.parent/directory))
    import panels as p,study,runtime_gate
    os.environ.pop("REP12B_QUIET",None)
    p.native.LOG=p.wire.LOG=RAW
    return p,study,runtime_gate
