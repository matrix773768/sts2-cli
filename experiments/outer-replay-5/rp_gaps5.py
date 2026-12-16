"""Retry only named failed directory enumerations using absolute NTFS long paths."""
from domain5 import *
from rp_pool5 import put5
from rp_scan5 import DEST,attrs,SCOPE
from rp_links5 import CONTROL
import gzip

EXT=CONTROL/"extended.jsonl.gz"
RECEIPT=CONTROL/"extended.json.gz"


def check_dir(path):
    p=Path(path)
    r=p.relative_to(SCOPE)
    assert r.parts and ".." not in r.parts
    for v in reversed([p,*p.parents[:len(r.parts)]]):
        if v==SCOPE:
            continue
        a=os.stat("\\\\?\\"+str(v),follow_symlinks=False).st_file_attributes
        assert not a&1024
    return r


def descend(absolute,items,skip):
    rel=check_dir(absolute)
    assert absolute==SCOPE/rel
    with os.scandir("\\\\?\\"+str(absolute)) as it:
        children=sorted(it,key=lambda t:t.name)
    for ent in children:
        p=absolute/ent.name
        if ent.stat(follow_symlinks=False).st_file_attributes&1024:
            skip.append([p.relative_to(SCOPE).as_posix(),"reparse"])
            continue
        if ent.is_dir(follow_symlinks=False):
            descend(p,items,skip)
        else:
            name=p.relative_to(SCOPE).as_posix()
            assert name not in items
            items[name]=[name,*attrs(p)]


def extract():
    gate(200000000)
    sc=read(DEST/"complete.json")
    all_items={}
    fixed=[]
    skips=[]
    roots=set()
    for key,h in sc["files"].items():
        f=DEST/key
        assert sha(f)==h
        x=read(f)
        for absolute,e in x["gaps"]:
            p=Path(absolute)
            rel=p.relative_to(SCOPE)
            assert rel.parts[0]==x["root"] and ".." not in rel.parts
            if not e.startswith("[WinError 3]"):
                skips.append([rel.as_posix(),e.split("]")[0]])
                continue
            more={}
            try:
                check_dir(p)
                descend(p,more,skips)
            except (OSError,AssertionError) as ex:
                skips.append([rel.as_posix(),type(ex).__name__])
                continue
            fixed.append([rel.as_posix(),len(more)])
            roots.add(x["root"])
            assert not all_items.keys()&more.keys()
            all_items.update(more)
    # A failed enumeration did not yield any children in the original shard.
    for root in roots:
        with gzip.open(DEST/(root+".jsonl.gz"),"rb") as f:
            for line in f:
                assert orjson.loads(line)[0] not in all_items
    buf=b"".join(orjson.dumps(t)+b"\n" for k,t in sorted(all_items.items()))
    tmp=EXT.with_suffix(f".{time.time_ns()}.part")
    with tmp.open("xb") as f:
        f.write(gzip.compress(buf,compresslevel=2,mtime=0))
        f.flush()
        os.fsync(f.fileno())
    tmp.rename(EXT)
    print(len(fixed),len(skips),len(all_items),sum(t[4] for t in all_items.values()),flush=True)
    print(put5(RECEIPT,dict(scope=pin(DEST/"complete.json"),new=pin(EXT),files=len(all_items),fixed=fixed,skipped=skips)))


if __name__=="__main__":
    extract()
