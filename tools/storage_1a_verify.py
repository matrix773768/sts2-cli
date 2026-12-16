"""Read-only STORAGE-1A v3 receipt check. Requires this machine's separate transaction volume."""
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1]
PRIVATE = BASE.parent / "storage-1a"
CLOSED = "72ed7febf4def64f8c2469caba8ceef39b83006bd42179e917798ee4af51b625"
PRUNE = "c9a9b383e2c5480cef6008c92bfc3c1c8b529da1965d59105385ac28f7f09354"


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def record(name):
    path = PRIVATE / name
    return json.loads(gzip.decompress(path.read_bytes()) if name.endswith(".gz") else path.read_bytes())


def main():
    if not __debug__ or sys.argv[1:]:
        raise ValueError("Run with assertions enabled and no arguments")
    assert digest(PRIVATE / "closed.json") == CLOSED
    sealed = record("closed.json")
    for name, h in sealed["details"].items():
        assert digest(PRIVATE / name) == h, name
    assert sealed["plan"] == PRUNE == digest(PRIVATE / "prune.json.gz")
    p = record("prune.json.gz")
    assert all(p["dry"].values()) and len(p["dry"]) == 4
    assert p["contract"] == digest(BASE / "docs/outer-replay-12-contract-v3.md")
    assert p["original"] == digest(BASE.parent / "storage-1/seal.json")
    assert digest(BASE.parent / "storage-1/hashreview.json.gz") == (
        "4544da5d7beb439f2f498d870cd00a1adf2f3caed9d4c89f15f22c42fad70c0a")
    paid = {}
    files = Counter()
    amount = Counter()
    chain = PRUNE
    for i, planned in enumerate(p["batches"]):
        for kind in ("intent", "settled"):
            name = f"{i:04}.{kind}.json"
            x = record("receipts/" + name)
            assert x["prev"] == chain and x["batch"] == i
            assert sorted(x["items"]) == sorted(planned)
            chain = sealed["hashes"][name]
            assert chain == sealed["details"]["receipts/" + name]
        assert x["audited"]
        for path, v in x["items"].items():
            r = p["items"][path]
            k = r["pack"]
            assert k in {f"S{j}" for j in range(1, 10)}
            assert r["upstream"] == p["caps"][k]["sha"]
            assert path not in paid and p["decision"][path]["allow"]
            assert v["status"] == "removed" and v["id"] == r["item"]
            assert v["bytes"] == r["allocated"]
            assert r["sha"] == p["decision"][path]["sha"]
            paid[path] = r["sha"]
            files[k] += 1
            amount[k] += v["bytes"]
    assert paid == sealed["paid"] and len(paid) == sealed["n"] == 1730
    assert not (paid.keys() & (p["side"].keys() | record("original.json.gz")["retained"].keys()))
    assert sealed["retained_nodes"] == 172 and sealed["retained"] == 58311
    a = sealed["account"]
    assert sum(amount.values()) == a["before"]["allocated"] - a["after"]["allocated"] + a["drift"]["allocated"]
    for k, v in sorted(p["caps"].items()):
        assert files[k] == sealed["counts"][k]["n"] and amount[k] == sealed["counts"][k]["allocated"]
        print(k, "removed", files[k], "kept", v["n"] - files[k], "allocated", amount[k])
    print("Reduced receipts and audit files verified. Live retained files require ../storage-1a/retained.py.")


if __name__ == "__main__":
    main()
