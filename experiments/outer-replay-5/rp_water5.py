"""Streaming projection of the file-ID inventory. No source mutation or cleaning."""
from domain5 import *
from rp_scan5 import SCOPE,DEST
from rp_links5 import CONTROL,BOOK,local
from rp_pool5 import put5
from collections import Counter,defaultdict
import gzip,ctypes,re

PROJ=CONTROL/"breakdown.json.gz"
def buckets(rel):
    f=rel.split("/")
    if len(f)==1:
        return "top",1
    n=3 if f[1] in ("logs","experiment-logs") and len(f)>3 else (2 if len(f)>2 and f[0].startswith("sts2-") else 1)
    return "/".join(f[:n]),n


def kind(path):
    p=path.lower()
    if "/.git/" in p or p.endswith("/.git"):
        return "git"
    if "/site-packages/" in p or "/venv/" in p:
        return "runtime"
    if p.endswith((".sqlite",".sqlite-wal",".sqlite-shm",".db",".db-wal",".db-shm")):
        return "database"
    if p.endswith((".pt",".ckpt",".pth",".safetensors",".onnx",".npz.partial")):
        return "model"
    if p.endswith((".exe",".dll",".pdb",".so",".lib",".pyd")):
        return "binary"
    if p.endswith((".rmeta",".rlib",".pyc",".obj",".o",".d")):
        return "intermediate"
    if p.endswith((".pkl",".npz",".npy",".pickle",".parquet",".arrow")):
        return "dataset"
    if p.endswith((".log",".stdout",".stderr",".out",".err")):
        return "output"
    if p.endswith((".json.gz",".jsonl.gz",".zst",".jsonl",".ndjson",".gz",".zstd")):
        return "stream"
    if p.endswith((".rs",".py",".cs",".cpp",".md",".ps1",".toml",".hpp",".js",".sh",".yaml",".lock",".json",".txt",".csv")):
        return "source-index"
    return "other"


def paths(partial=False):
    sc=read(DEST/"scope.json")
    if not partial:
        complete=read(DEST/"complete.json")
        assert complete["scope"]==sha(DEST/"scope.json")
        assert len(complete["files"])==len(sc["roots"])+1
    for key in ["top"]+sc["roots"]:
        p=DEST/(key+".jsonl.gz")
        meta=DEST/(key+".done.json")
        if not meta.exists():
            assert partial
            chunks=sorted(DEST.glob(key+".jsonl.*.part"))
            if not chunks:
                continue
            p=chunks[-1]
        elif not partial:
            assert sha(meta)==complete["files"][meta.name]
            assert read(meta)["sha256"]==sha(p)
        with gzip.open(p,"rb") as f:
            try:
                for b in f:
                    if b.endswith(b"\n"):
                        yield orjson.loads(b)
            except EOFError:
                assert partial and p.suffix==".part"
    if not partial:
        from rp_gaps5 import RECEIPT
        extra=read(RECEIPT)
        assert extra["scope"]==pin(DEST/"complete.json")
        with gzip.open(open_pin(extra["new"]),"rb") as f:
            for line in f:
                yield orjson.loads(line)


def physical(partial=False):
    links=defaultdict(list)
    for x in paths(partial):
        if x[3]>1:
            links[(x[1],x[2])].append(x)
        else:
            yield x,[]
    for group in links.values():
        group.sort()
        assert len(group)<=group[0][3] and len({(x[3],x[4],x[5]) for x in group})==1
        yield group[0],[x[0] for x in group[1:]]


def priority():
    # Avoid Idle starvation; interleave voluntary yields with read-only, pre-indexed batches.
    k=ctypes.windll.kernel32
    assert k.SetPriorityClass(ctypes.c_void_p(-1),0x4000)


def summarize(partial=False):
    gate(400000000)
    roots=Counter()
    groups=Counter()
    types=Counter()
    measured=Counter()
    stats=defaultdict(Counter)
    sections=defaultdict(Counter)
    links=[]
    samples={}
    for i,(x,alias) in enumerate(physical(partial)):
        if i%100000==0:
            gate(300000000)
        path,volume,idx,count,l,b,a,t=x
        group,n=buckets(path)
        category=kind(path)
        if count>1:
            links.append([x,alias])
        scope=group.split("/")[0]
        roots[scope]+=b
        groups[group]+=b
        types[category]+=b
        measured["physical"]+=b
        measured["logical"]+=l
        measured["files"]+=1
        measured["names"]+=1+len(alias)
        measured["logical_including_aliases"]+=l*(1+len(alias))
        measured["unknown"]+=b*int(bool(a&0x4a00 or b%4096))
        measured["newer"]+=b*int(t>=START.timestamp())
        stats[group][category]+=b
        child=path.split("/")[n:-1]
        detail="/".join(child[:2 if len(child)>1 and (child[0].startswith("20") or child[0] in ("first","main","large","reserve")) else 1])
        sections[group][detail]+=b
        if b>=1000000 and (group,category) not in samples:
            samples[group,category]=path
    print(measured,flush=True)
    out=CONTROL/"partial.json.gz" if partial else PROJ
    print(put5(out,dict(roots=roots,groups=groups,types=types,measured=measured,stats=stats,sections={
         k:v.most_common(20) for k,v in sections.items()},links=links,samples=[[g,t,p] for (g,t),p in samples.items()])),flush=True)


if __name__=="__main__":
    summarize("partial" in sys.argv)
