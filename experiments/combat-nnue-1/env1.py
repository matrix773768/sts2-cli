"""Location and immutable local experiment records."""

import os, json, hashlib, sys, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ASSET = REPO.parent / "sts2-assets"
LOG = ASSET / "experiment-logs"
OUT = LOG / "combat-nnue-1" / os.environ.get("NNUE_RUN", "run01")
S10 = LOG / "combat-solve-10/run01"
assert __debug__ and OUT.resolve().parent == LOG / "combat-nnue-1"
DOC = REPO / "docs/combat-nnue-1" if OUT.name == "run01" else OUT / "tables"
os.environ.update(OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="2")
sys.path.insert(0, str(REPO / "engine/CombatValue"))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pin(f):
    return sha(f.read_bytes())


def read(f):
    return json.loads(f.read_bytes())


def guard():
    assert not (OUT / "closed.json").exists()
    assert shutil.disk_usage(LOG).free > 100_000_000_000
    OUT.mkdir(parents=True, exist_ok=True)


def write(f, x):
    guard()
    data = (
        x
        if isinstance(x, bytes)
        else (json.dumps(x, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    )
    f.parent.mkdir(exist_ok=True, parents=True)
    if f.exists():
        assert f.read_bytes() == data, f
    else:
        with f.open("xb") as o:
            o.write(data)


def split(seed):
    k = int(sha(f"nnue1:{seed}".encode())[:16], 16) % 20
    return 2 if k < 3 else 1 if k < 5 else 0
