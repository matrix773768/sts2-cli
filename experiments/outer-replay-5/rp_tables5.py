"""Immutable small tables and descriptive world bootstrap. No reading labels from other projects."""
from domain5 import *
from collections import Counter,defaultdict
from statistics import fmean
from hashlib import sha256
from functools import lru_cache
import csv,io,gzip
import numpy as np

RESULTS=HERE/"results"
def write(p,blob):
    p.parent.mkdir(exist_ok=True,parents=True)
    if p.is_file():
        assert p.read_bytes()==blob,("different prior output",p)
    else:
        tmp=p.with_suffix(f".{time.time_ns()}.stage")
        with tmp.open("xb") as f:
            f.write(blob)
            f.flush()
            os.fsync(f.fileno())
        tmp.rename(p)
    return sha(p)


def table(name,rows,cols=None):
    assert rows
    b=io.StringIO(newline="")
    fields=list(dict.fromkeys(k for r in rows for k in r)) if cols is None else cols
    c=csv.DictWriter(b,fields,lineterminator="\n",extrasaction="ignore")
    c.writeheader()
    for row in rows:
        def scalar(x):
            if isinstance(x,(dict,tuple,list)):
                return orjson.dumps(x,option=orjson.OPT_SORT_KEYS).decode()
            if isinstance(x,bool):
                return int(x)
            if isinstance(x,float):
                assert np.isfinite(x)
                return round(x,8)
            return x
        c.writerow({k:scalar(v) for k,v in row.items() if k in fields})
    return write(RESULTS/(name+".csv"),b.getvalue().encode("utf-8-sig"))


def small(name,d):
    blob=orjson.dumps(d,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY)
    path=RESULTS/name
    if name.endswith(".gz"):
        blob=gzip.compress(blob,compresslevel=6,mtime=0)
    return write(path,blob)


def avg(xs):
    a=[x for x in xs if x is not None]
    return fmean(a) if a else None


@lru_cache(None)
def sampling(n):
    return np.random.default_rng(512883+n).integers(0,n,size=(10000,n))


def describe(by):
    values={k:avg(v) for k,v in sorted(by.items())}
    values={k:v for k,v in values.items() if v is not None}
    n=len(values)
    if not n:
        return dict(worlds=0)
    a=np.asarray(list(values.values()),dtype=np.float64)
    effect=np.abs(a)
    lo,hi=np.quantile(a[sampling(n)].mean(1),[.025,.975])
    best=int(np.argmax(a))
    biggest=int(np.argmax(effect))
    return dict(worlds=n,mean=float(a.mean()),low=float(lo),high=float(hi),
        pos=int((a>1e-10).sum()),neg=int((a< -1e-10).sum()),tie=int((effect<=1e-10).sum()),
        top=list(values)[best],largest_abs=list(values)[biggest],
        share=float(effect.max()/effect.sum()) if effect.sum() else None,
        drop_max=float(np.delete(a,best).mean()) if n>1 else None,
        drop_abs=float(np.delete(a,biggest).mean()) if n>1 else None)


def explain(rows,field):
    g=defaultdict(list)
    for t in rows:
        x=field(t) if callable(field) else t.get(field)
        g[t["seed"]].append(x)
    return describe(g)


def trend(rows,cols,**part):
    return [dict(**part,metric=k,**explain(rows,k)) for k in cols]


def delta(a,b):
    return a-b if a is not None and b is not None else None


def paired(rows,cols,arm,control,units=("seed",),arm_key="arm"):
    pairs=defaultdict(dict)
    for t in rows:
        if t[arm_key] in (arm,control):
            key=tuple(t[k] for k in units)
            assert t[arm_key] not in pairs[key]
            pairs[key][t[arm_key]]=t
    assert all(len(g)==2 for g in pairs.values())
    return [dict(**dict(zip(units,k)),**{col:delta(g[arm].get(col),g[control].get(col)) for col in cols})
            for k,g in pairs.items()]


def read_ref(p):
    return read(open_pin(p))
