from pathlib import Path
import gzip, hashlib, json, os, time, sys
from datetime import datetime
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ASSET = REPO.parent / "sts2-assets"
OUT = REPO / "experiments/m1-rep-12c"
LOG = ASSET / "experiment-logs/rep12c-v1"
BUILD = ASSET / "engine-builds/rep12c-v1"
BASE = ASSET / "engine-builds/rep12a1-default-v1"
EXE = BUILD / "target/release/rep12c.exe"
START = datetime.fromisoformat("2026-12-04T11:55:48+08:00").timestamp()
END = START + 7200
for directory in [OUT, LOG]: directory.mkdir(parents=True, exist_ok=True)
def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)
def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(value, ensure_ascii=False, separators=(",",":"), allow_nan=False).encode()
    tmp = path.with_name(f"{path.name}.{os.getpid()}.part")
    tmp.write_bytes(gzip.compress(raw,1) if path.suffix == ".gz" else raw)
    os.replace(tmp,path)
def sha(path):
    digest=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1<<20),b""):digest.update(block)
    return digest.hexdigest()

