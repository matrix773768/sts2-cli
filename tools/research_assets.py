"""Resolve and verify an immutable local asset before use. Paths in Git are relative."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get("STS2_ASSET_ROOT", REPO.parent / "sts2-assets")).expanduser().resolve()
KINDS = ("checkpoints","trajectories","tactical-labels","experiment-logs","engine-builds","manifests")

def resolve(rel):
    path = Path(rel)
    if path.is_absolute() or ".." in path.parts or not path.parts or path.parts[0] not in KINDS:
        raise ValueError(f"invalid asset path {rel}")
    actual = (ROOT / path).resolve()
    if not actual.is_relative_to(ROOT) or actual.is_relative_to(REPO) or ROOT.is_relative_to(REPO):
        raise ValueError("assets require an external root")
    return actual

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()

def entry(path):
    return dict(path=path.relative_to(ROOT).as_posix(),size=path.stat().st_size,sha256=sha(path))

def verify(item):
    path=resolve(item["path"])
    if path.stat().st_size!=item["size"] or sha(path)!=item["sha256"]:
        raise ValueError(f"asset identity mismatch {path}")
    return path

def rows(manifest,split="train"):
    item=manifest["files"][split]
    with gzip.open(verify(item),"rt",encoding="utf8") as f:
        for line in f:
            record=json.loads(line)
            if record["split"]!=split:raise ValueError("split mismatch")
            yield record

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("manifest",type=Path)
    parser.add_argument("--split",choices=["train","confirm","diagnostic"])
    args=parser.parse_args()
    m=json.loads(args.manifest.read_text(encoding="utf8"))
    if args.split:
        print(sum(1 for _ in rows(m,args.split)))
    else:
        for item in m["files"].values():print(verify(item))
