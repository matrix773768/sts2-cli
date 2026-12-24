"""Offline check of POR-3 reservations. Upstream exclusions still apply."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

EXPECTED = '85f03579b8b7c9097b51dcd746569602433fdbd358d72541f4bd8f3208380a79'

def keys(row):
    if len(row) != 3 or any(type(x) != int for x in row):
        raise ValueError("Each row must contain three lossless integers")
    seed, master, low = row
    if not (0 <= master < 2**64 and (master & 0xffffffff) == low):
        raise ValueError("Invalid uint64 or mismatched low32")
    return seed, master, low

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("--new", type=Path, help="Optional JSONL, one [seed, master, low32] per new ancestor")
    args = p.parse_args()
    raw = args.file.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("Check deep-exclude.gz against the POR-3 d27458e3 archive")
    doc = json.loads(gzip.decompress(raw))
    rows = [keys(r) for r in doc['rows']]
    if len(rows) != 57222 or any(len(set(c)) != len(rows) for c in zip(*rows)):
        raise ValueError("Historical manifest count or uniqueness error")
    banned = set()
    for seed, master, low in rows:
        banned.update((seed & 0xffffffff, low))
    count = 0
    if args.new:
        with args.new.open(encoding="utf-8-sig") as f:
            for n, line in enumerate(f, 1):
                seed, master, low = keys(json.loads(line))
                current = {seed & 0xffffffff, low}
                if not (0 < seed < 2**32 and low and len(current) == 2) or banned & current:
                    raise ValueError(f"Reserved or duplicate u32 key at line {n}")
                banned.update(current)
                count += 1
    print(f"OK: POR-3 rows={len(rows)}, proposed={count}. Check DATA and upstream blind lists separately.")

if __name__ == '__main__':
    main()
