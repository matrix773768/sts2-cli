"""Reuse the verified TEMP-2B cache and pack only the original public C inputs."""
from collections import Counter
from time import perf_counter

import numpy as np
import torch

from capacity_paths import sha
from corpus_io import manifest
from encode_corpus import Cache
from study_paths import INDEX, OUT, ROOMS, TWO_A, read
from train_value import parity as historical_parity

EXPECTED = (32577, 208116, 32768, 376336)


def open_corpus():
    started = perf_counter()
    src, catalog = manifest()
    frozen = read(OUT / "cache-contract.json")
    index = read(OUT / "cache-index.json")
    assert frozen["policy"] == "U5313+old C+O96"
    assert frozen["raw_index"] == sha(INDEX)
    assert frozen["proof"] == sha(TWO_A / "native-proof-index.json.gz")
    assert frozen["raw_catalog"] == src["legacy_catalog"]
    assert frozen["production"] == src["identity"]
    cache = Cache(verify=True)
    units = tuple(len(rows) for rows in cache.pools.values())
    if units != EXPECTED or cache.aliases != 65345:
        raise ValueError(f"Unexpected TEMP-2B inventory: {units}")
    assert sum(len(ref["admit"]) for ref in src["shards"]) - units[0] - units[2] == 191
    ident = dict(index=cache.identity, contract=index["identity"], raw_index=frozen["raw_index"],
                 raw_catalog=frozen["raw_catalog"], raw_proof=frozen["proof"], production=frozen["production"],
                 verified_cache_shards=len(index["files"]), original_cache_bytes=cache.bytes,
                 original_cache_C=index["rows"], removed_natural_aliases=cache.aliases,
                 historical_elite_holdout_groups=191, train_C=845832,
                 pools={f"{ROOMS[r]}/{tag}": len(rows) for (r, tag), rows in cache.pools.items()},
                 natural_shards=len(catalog["natural"]), load_verify_s=perf_counter()-started)
    return cache, ident


def pack(cache, ids):
    arr = cache.arr
    positions = arr["ptr"][ids]
    width = np.arange(positions[:, 3].max())
    active = width < positions[:, 3, None]
    addresses = positions[:, 0, None] + width
    entities = np.where(active, arr["entity"][np.where(active, addresses, 0)], 0)
    table_ids, inverse = np.unique(np.r_[np.int32(0), entities.ravel()], return_inverse=True)
    table = torch.from_numpy(arr["card"][table_ids])
    indices = torch.from_numpy(inverse[1:].reshape(entities.shape).astype(np.int32))
    groups = 1 + int(positions[:, 5].max())
    return (table, indices, groups), torch.from_numpy(cache.targets[ids])


def transfer(batch, device):
    (table, indices, groups), targets = batch
    return (table.to(device), indices.to(device), groups), targets.to(device)


def prove_pack(cache, sampler):
    before = perf_counter()
    sources = historical_parity(cache)
    for _ in range(12):
        ids = sampler.next()
        original, target = cache.batch(ids)
        (table, indices, groups), quick_target = pack(cache, ids)
        assert groups == original.groups
        assert torch.equal(indices, original.indices) and torch.equal(table, original.table)
        assert torch.equal(target, quick_target)
        assert np.array_equal(quick_target.numpy(), cache.meta[ids, 7] - cache.meta[ids, 8])
    return dict(raw_v2_parity=sources, packed_batches=12, bit_exact_packed_C=1920,
                wall_s=perf_counter()-before)


def entity_stats(cache, batches):
    info = Counter()
    padding = []
    for batch in batches:
        pos = cache.arr["ptr"][batch]
        info.update(map(int, pos[:, 3]))
        padding.append(dict(entities=int(pos[:, 3].sum()), width=int(pos[:, 3].max()),
                            groups=1+int(pos[:, 5].max()), padding=int(160*pos[:, 3].max()-pos[:, 3].sum())))
    return dict(entity_histogram=dict(info), by_batch=padding)
