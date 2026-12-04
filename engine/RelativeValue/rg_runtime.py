"""Bound the inherited frozen simulator IPC to REP-12G's private output tree."""

import hashlib
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from rg_contract import ASSET, EXE, OUT, RAW, RESERVE, SPLITS, bindings, read, seal, sha
from fv_runtime import p

p.native.LOG = p.wire.LOG = RAW
p.worlds.DATA = RAW / 'roots'
p.worlds.SPLITS = SPLITS


def seed_for(*values):
    digest=hashlib.blake2b(repr(values).encode(),digest_size=8,person=b'REP-12G').digest()
    return int.from_bytes(digest,'little') & ((1<<63)-1)


def batches(xs,n):
    return [xs[i:i+n] for i in range(0,len(xs),n)]


def parallel(fn, units, workers=14):
    def unit(value):
        if time.time() >= RESERVE-45:
            raise RuntimeError('Archive reserve reached')
        return fn(value)
    if not units: return []
    with ThreadPoolExecutor(min(workers,len(units))) as pool:
        return list(pool.map(unit,units))


def root_entries(split,count):
    from rg_contract import source_check
    first, limit = SPLITS[split]
    assert count <= limit and count % 8 == 0
    p.worlds.baseline(split,count)
    entries=p.worlds.roots(split,count)
    source_check(split,(q['seed'] for q,_ in entries))
    paths=[x for x in sorted((p.worlds.DATA/'greedy'/split).glob('*.json.gz'))
           if first <= int(x.name.split('.')[0]) < first+count]
    worlds=[w for path in paths for w in read(path)]
    assert sorted(w['world'] for w in worlds)==list(range(first,first+count))
    manifest=[bindings(x) for x in paths]
    seal(f'worlds-{split}-{count}.json',dict(split=split,start=first,count=count,fights=len(entries),assets=manifest))
    seal(f'world-coverage-{split}-{count}.json',dict(
        finished_worlds=sum(bool(w['settled']) for w in worlds),
        source_status=dict(Counter(w['status'] for w in worlds)),
        no_battle=[dict(world=w['world'],status=w['status']) for w in worlds if not w['settled']]))
    assert {q['seed'] for q,_ in entries}=={w['world'] for w in worlds if w['settled']}
    return entries


def native(jobs,exe=EXE):
    return p.sim(jobs,exe)
