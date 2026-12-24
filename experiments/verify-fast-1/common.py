"""Local, immutable, out-of-library engineering namespace."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'combat-por-3'))
import pobase as base
from pobase import (W,R,E,A,L,Q,U,V,B,Y,health,read,fh,now,clock,raw,sig,sha,bind,
                    os,subprocess,json,hashlib,orjson,time,gzip,Counter,defaultdict,contextlib)
D=R/'docs/verify-fast-1'
T=L/'verify-fast-1/run01'
HOME=T.parent
sys.path.insert(0,str(D/'handoff'))
import audit_sample
assert __debug__ and H==E/'verify-fast-1' and A==W/'sts2-assets'
def guard(reserve=0):
    h=health()
    if h['ac']!=1 or h['ram']<3.9e9 or h['free']<71e9+reserve:
        raise RuntimeError(('resource stop',h))
    assert not read(B/'owner.json') and read(B/'status.json')['state']=='error'
    assert read(Y/'control.json')['action']=='pause' and (U/'closed.json').is_file()
    return h
def put(p,x,level=1):
    p=p.resolve()
    assert HOME in p.parents or D in p.parents,p
    assert T not in p.parents or not (T/'closed.json').exists()
    assert D not in p.parents or not (D/'SEAL.json').exists()
    p.parent.mkdir(parents=True,exist_ok=True)
    b=x if isinstance(x,bytes) else x.encode() if isinstance(x,str) else raw(x)
    if p.suffix=='.gz':b=gzip.compress(b,compresslevel=level,mtime=0)
    if p.exists():
        assert p.read_bytes()==b,p
    else:
        tmp=p.with_name(f'{p.name}.{os.getpid()}.{time.time_ns()}.partial')
        with tmp.open('xb') as f:
            f.write(b);f.flush();os.fsync(f.fileno())
        tmp.rename(p)
    return sha(b)
def pinned(row):
    p=A/row['path']
    assert p.is_file() and p.stat().st_size==row['bytes'] and fh(p)==row['sha256'],p
    return p
