"""Stream archived natural samples and joined same-root alternatives without duplicate C starts."""
from functools import lru_cache

from prod_paths import OUT, checked, read, sha


@lru_cache(maxsize=4)
def _read_pin(path, sha256):
    return read(checked(dict(path=path, sha256=sha256)))


def pinned(ref):
    return _read_pin(ref["path"],ref["sha256"])


def paired(index=OUT / "shard-index.json.gz", split=None):
    """Yield entry, root and branch rows; only quota-admitted groups are included."""
    ledger = read(index)
    for ref in ledger["shards"]:
        if not ref["admit"]:
            continue
        receipt = pinned(ref)
        assert ledger["identity"] == receipt["identity"]
        files = receipt["proofs"]
        pairs = pinned(files["pairs"])["rows"]
        if split is not None and all(pairs[i]["split"] != split for i in ref["admit"]):
            continue
        natural = {r["id"]:r for r in pinned(files["natural"])["rows"] if "id" in r}
        branches = {r["id"]:r for r in pinned(files["branches"])["rows"]}
        for i in ref["admit"]:
            row = pairs[i]
            if split is None or row["split"] == split:
                yield natural[row["natural"]], row, [branches[c["record"]] for c in row["choices"][1:]]


def natural(index=OUT / "shard-index.json.gz", split=None):
    """All old verified natural records once, then verified fresh natural tapes once."""
    ledger = read(index)
    catalog_path = index.parent / "legacy-catalog.json.gz"
    assert ledger["legacy_catalog"] == sha(catalog_path)
    catalog = read(catalog_path)
    if split is None or split == "train":
        for ref in catalog["natural"]:
            for e in pinned(ref)["records"]:
                if e["verified"]:
                    yield dict(e, id=f"{e['seed']}:{e['offset']}", split="train")
    for ref in ledger["shards"]:
        if ref["origin"] == "12J":
            continue
        receipt = pinned(ref)
        for row in pinned(receipt["proofs"]["natural"])["rows"]:
            if "proof" in row and (split is None or row["split"] == split):
                yield dict(row, C=row["natural"]["C"], steps=row["natural"]["steps"], **row["result"])


def samples(index=OUT / "shard-index.json.gz", split="train"):
    """Public MC records with outcome as a target. Pair aliases are absent from this pointwise iterator."""
    for e in natural(index,split):
        for i, (_, c) in enumerate(e["C"]):
            yield (e["id"],i), e["room"], e["seed"], e["deck"], c, c["hp"] - e["hp"], "natural"
    for e,g,branches in paired(index,split):
        for option, branch in zip(g["choices"][1:],branches,strict=True):
            c = option["C"]
            yield (branch["id"],0), e["room"], e["seed"], e["deck"], c, option["target"], "branch-start"
            for i, (_,c) in enumerate(branch["later_C"],1):
                yield (branch["id"],i), e["room"], e["seed"], e["deck"], c, c["hp"] - branch["hp"], "branch-later"
