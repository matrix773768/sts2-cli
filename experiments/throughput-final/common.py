"""Read the sealed capacity archive. All paths relative to the original asset root."""
import gzip
import hashlib
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ASSET = REPO.parent / "sts2-assets"
LOG = ASSET / "experiment-logs"
EXTERNAL = LOG / "throughput-final"
TP8 = LOG / "throughput-8"
BASE = "b99954313dd1da4eba8d0abf63f75092606c636c"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    tmp = path.with_suffix(path.suffix + ".writing")
    with tmp.open("xb") as f:
        f.write(gzip.compress(data, compresslevel=1, mtime=0) if path.suffix == ".gz" else data)
    tmp.rename(path)


def check_disk():
    free = shutil.disk_usage(ASSET).free
    if free < 150_000_000_000:
        raise RuntimeError(f"storage stop: {free}")
    if free < 180_000_000_000:
        print(f"storage warning {free}", flush=True)
    return free


class Archive:
    def __init__(self):
        arch = HERE.with_name("throughput-8")
        index = arch / "external-index.json.gz"
        assert sha(index.read_bytes()) == read(arch / "archive.json")["index"]
        self.refs = {r["path"]: r for r in read(index)}
        self.checked = {}

    def get(self, path):
        name = path.relative_to(ASSET).as_posix()
        data = path.read_bytes()
        ref = self.refs[name]
        assert sha(data) == ref["sha256"] and len(data) == ref["bytes"], name
        self.checked[name] = ref
        return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def frozen_cases(cases):
    """For every ancestor choose N:N:E:E:Boss by a hash independent of outcomes."""
    from collections import defaultdict
    menus = defaultdict(lambda: defaultdict(list))
    for row in cases:
        menus[row["act"], row["menu"]["seed"]][row["tier"]].append(row)

    def rank(value):
        return sha(f"throughput-final/v1/{value}".encode())

    order = sorted(menus, key=lambda k: rank(k[1]))
    selected = []
    for act in (1, 2):
        groups = [key for key in order if key[0] == act]
        assert len(groups) == 36
        for i, key in enumerate(groups):
            for tier, count in (("N", 2), ("E", 2), ("Boss", 1)):
                group = sorted(menus[key][tier], key=lambda v: rank(v["id"]))
                selected.extend((row, i < 12) for row in group[:count])
    assert len(selected) == 360 and sum(detailed for _, detailed in selected) == 120
    return selected
