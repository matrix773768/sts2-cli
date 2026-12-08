"""Parallel verification of completed sources while the first inventory scan runs."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from hashlib import sha256
import gzip
import os
import shutil
from time import perf_counter, time

import orjson

from ov_paths import ASSET, OUT, RAW, read, save

CANONICAL = OUT / "production-train.json"
RECEIPT = OUT / "production-train-verified-copy.json"


def inspect(spec):
    if CANONICAL.exists():
        return None
    path = RAW / "source" / "train" / f'{spec["seed"]}.json.gz'
    encoded = path.read_bytes()
    row = orjson.loads(gzip.decompress(encoded))
    assert row["spec"] == spec and row["verified"] and row["result"]["verified"]
    assert not row["result"]["invalid"] and len(row["world"]["tape"]) == row["native_transcript"]["steps"]
    entry = dict(path=path.relative_to(ASSET).as_posix(), sha256=sha256(encoded).hexdigest(), bytes=len(encoded))
    assay = row["terminal_boss"] and "z" in row["terminal_boss"]
    times = {k: v for k,v in row["result"].items() if isinstance(v,(int,float)) and k.endswith("_s")}
    return dict(spec=spec, file=entry), row["status"], len(row["world"]["ov_fights"]), (
        "official_parity" in row), (row["world"]["boss"] if assay else None), times, row["seconds"]


def run():
    if CANONICAL.exists():
        return
    if RECEIPT.exists():
        publish()
        return
    tick = perf_counter()
    specs = read(OUT / "plan-train.json")
    assert len(specs) == read(OUT / "production-freeze.json")["sizes"]["train"]
    stats, sums, bosses = (Counter() for _ in range(3))
    sources = []
    with ProcessPoolExecutor(max_workers=8) as pool:
        for i, row in enumerate(pool.map(inspect, specs, chunksize=16)):
            if CANONICAL.exists():
                return
            assert row is not None
            pin, status, entries, parity, boss, hours, wall = row
            stats[status] += 1
            stats["natural_entries"] += entries
            stats["resolved"] += status in ("Boss1Clear", "Death")
            stats["parity"] += parity
            if boss is not None:
                stats["assays"] += 1
                bosses[boss] += 1
            sums.update(hours)
            sums["inclusive_s"] += wall
            sources.append(pin)
            if (i+1) % 512 == 0:
                print("independently scanned", i+1, "of", len(specs), flush=True)
    assert len(sources) == len(specs)
    jobs = [read(f) for f in (OUT / "jobs").glob("ov_collect-*.json")]
    original_start = min((j["start"] for j in jobs if j["args"] == ["training_sources"]),
                         default=datetime.fromisoformat(read(OUT / "clock.json")["started"]).timestamp())
    summary = dict(stats=stats, bosses=bosses, summed_seconds=sums, pins=sources, assigned=len(specs),
                   produced=len(sources), joint_wall_s=time()-original_start, lanes=8,
                   parallel_census_s=perf_counter()-tick)
    save(RECEIPT, summary)
    publish()
    print("equivalent inventory scan completed", len(sources), round(summary["parallel_census_s"],2), flush=True)


def publish():
    pending = CANONICAL.with_suffix(".census-publish.writing")
    shutil.copyfile(RECEIPT, pending)
    try:
        # On Windows rename creates the destination atomically and fails if
        # the original scanner already published its own verified manifest.
        os.rename(pending, CANONICAL)
    except FileExistsError:
        pending.unlink()


if __name__ == "__main__":
    run()
