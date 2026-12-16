"""Verify the fixed STORAGE-1 local evidence and disjoint review packages, read only.

This verifies the archived observation. Use the separately pinned local restore.py
without --restore for a live check of retained sources and missing destinations.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat

SEAL = "093ff4bce858a07257d877743fcb1745993eccd5b6c51cbc6a491e8cf3dc8d54"
ROOT = Path(__file__).resolve().parents[2] / "storage-1"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def regular(path, directory=False):
    s = path.lstat()
    require(not getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            "reparse point")
    require((stat.S_ISDIR if directory else stat.S_ISREG)(s.st_mode), "unexpected type")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify():
    regular(ROOT, True)
    index = ROOT / "seal.json"
    regular(index)
    require(digest(index) == SEAL, "unrecognized seal")
    seal = json.loads(index.read_bytes())
    require(seal["closed"], "unfinished transaction")
    for name, expected in seal["pins"].items():
        path = ROOT
        parts = PurePosixPath(name).parts
        require(parts and not name.startswith("/") and ".." not in parts and
                ":" not in name and "\\" not in name, "invalid relative name")
        for i, part in enumerate(parts):
            path = path / part
            regular(path, i + 1 < len(parts))
        require(digest(path) == expected, "local audit digest changed")
    report = json.loads((ROOT / "balance.json").read_bytes())
    removed = sum(row["allocated"] for row in report["by"].values())
    drift = report["git_drift"]["allocated"]
    require(len(report["delta"]) == 5 and drift == 4096 and
            report["before"]["allocated"] - report["after"]["allocated"] + drift == removed,
            "inconsistent gross release")
    for label, closed in report["transactions"].items():
        job = ROOT / "transactions" / label
        require(closed["sha"] == digest(job / "manifest.json.gz") and
                closed["log"] == digest(job / "events.jsonl"), "changed transaction")
        active = set()
        prev = "0" * 64
        for seq, line in enumerate((job / "events.jsonl").read_bytes().splitlines()):
            event = json.loads(line)
            require(event["seq"] == seq and event["prev"] == prev and
                    event["manifest"] == closed["sha"], "broken journal")
            prev = event.pop("h")
            raw = json.dumps(event, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False).encode()
            require(hashlib.sha256(raw).hexdigest() == prev, "broken checksum")
            key = event["batch"]
            if event["action"] == "intent":
                require(key not in active, "repeated intent")
                active.add(key)
            else:
                require(event["action"] in ("settled", "rolled-back"), "unknown receipt")
                active.remove(key)
        require(not active, "pending batch")
    ids = set()
    total = 0
    for key, package in report["packages"].items():
        file = ROOT / "candidates" / (key + ".jsonl.gz")
        require(digest(file) == package["sha"], "package changed")
        size = count = 0
        with gzip.open(file, "rb") as stream:
            for line in stream:
                row = json.loads(line)
                identity = (row["vol"], row["uid"])
                require(identity not in ids, "duplicate physical file")
                ids.add(identity)
                count += 1
                size += row["allocated"]
        require(count == package["n"] and size == package["allocated"], "package totals")
        print(key, count, size, package["sha"])
        total += size
    print("sealed files", len(seal["pins"]), "gross release", removed)
    print("review only", len(ids), total)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    verify()
