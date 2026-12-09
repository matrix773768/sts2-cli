"""Index FULL Legacy terminal worlds once without duplicating the historical bundles."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
import gzip
from time import perf_counter

import orjson

from review_job import ARM, BASE, HISTORY, POLICY, PRIOR, open_pin, output, pin, read, save, sha


def read_gzip(ref):
    return orjson.loads(gzip.decompress(open_pin(ref).read_bytes()))


def extract(part):
    worlds = read_gzip(part["raw"])
    assert [r["seed"] for r in worlds] == part["seeds"]
    rows = []
    for bundle in worlds:
        seed = bundle["seed"]
        row = bundle["arms"][ARM]
        identity = dict(seed=seed, source=part["raw"], arm=ARM, status=row["status"])
        if not row["verified"] or row["verification"] != "FULL" or row["status"] not in ("Death", "Boss2Clear"):
            rows.append(identity | {"eligible": False})
            continue
        assert row["variant"] == ["Official", "off", "W"] and row["result"]["arm"] == "B2-NBC"
        assert row["proof"]["actual"] and row["proof"]["outside"]
        world = row["world"]
        fight = world["settled"][-1]
        e = next(s for s in world["ov_fights"] if s["step"] == fight["entry_step"])
        rows.append(identity | dict(eligible=True, verification="FULL", act=e["entry"]["act"], room=fight["room"],
                         encounter=fight["enc"], floor=fight["floor"], boss=fight["boss"], entry_step=fight["entry_step"],
                         entry_hp=fight["entry"], final_hp=fight["hp"], win=fight["win"],
                         end_step=fight["actions"][-1][0], tape=world["tape"], hash=world["hash"],
                         settlements=[[f["actions"][-1][0], f["hp"]] for f in world["settled"]]))
    return rows


def main():
    arg = ArgumentParser(description=__doc__)
    arg.add_argument("--workers", type=int, default=6)
    cli = arg.parse_args()
    t = perf_counter()
    index = HISTORY/"confirm-v1/result.json"
    locked = {r["path"]: r for r in read(PRIOR/"external-index.json")}
    index_ref = pin(index)
    assert index_ref == locked[index_ref["path"]]
    parts = read(index)["parts"]
    assert all(part["raw"] == locked[part["raw"]["path"]] for part in parts)
    rows = []
    with ProcessPoolExecutor(max_workers=cli.workers) as pool:
        for i, result in enumerate(pool.map(extract, parts), 1):
            rows.extend(result)
            if i % 16 == 0:
                print(f"{i}/{len(parts)} shards", flush=True)
    assert len({row["seed"] for row in rows}) == len(rows) == 1024
    fields = ["act", "room", "encounter", "status"]
    counts = Counter("/".join(str(row[k]) for k in fields) if row["eligible"] else row["status"] for row in rows)
    path = output()/"eligible.json.gz"
    save(path, rows)
    save(output()/"result.json", dict(base=BASE, history=index_ref, policy=sha(POLICY),
        index=pin(path), counts=counts, rows=len(rows), elapsed_s=perf_counter()-t))


if __name__ == "__main__":
    main()
