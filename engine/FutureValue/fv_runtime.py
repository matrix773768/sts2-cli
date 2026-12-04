"""The established simulator IPC and frozen outside and value models."""

from fv_contract import ASSET, EXE, OUT, RAW, RESERVE, SPLITS, check_seeds, read, sha
from rollouts import p

p.native.LOG = p.wire.LOG = RAW
p.worlds.DATA = RAW/'roots'
p.worlds.SPLITS = SPLITS


def simulate(jobs, *, score=None, outer=None, exe=EXE):
    check_seeds(q['seed'] for q in jobs)
    return p.sim(jobs,exe,outer,score)


def roots(split,n):
    p.worlds.baseline(split,n)
    entries=p.worlds.roots(split,n)
    assert len({q['seed'] for q,_ in entries})==n
    check_seeds(q['seed'] for q,_ in entries)
    return entries


def pins():
    result=read(OUT/'protocol.json')['frozen']
    for k,v in result.items():
        assert sha(ASSET/v['path'])==v['sha256'],k
    return result


def engine_stamp():
    return read(OUT/'build.json')['executable']['sha256']
