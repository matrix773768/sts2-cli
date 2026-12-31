"""Containers for public menus can have any number of entries, unlike 60-episode physical shards."""
from resume import *
def unroll(p):
    y=read(p.with_suffix('.ok'))
    assert y['sha']==digest(p)
    v=orjson.loads(gzip.open(p).read())
    assert len(v)==y['n']
    return v
if __name__=='__main__':
    if sys.argv[1]=='play':
        import transport as t
        t.unpack=unroll
        for a in t.CELLS[int(sys.argv[2])::4]:
            if now()<HAND:t.do_one(a,360)
    elif sys.argv[1]=='first':
        import first_change as f
        f.unpack=unroll
        f.report()
