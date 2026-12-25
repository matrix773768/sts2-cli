"""Local, immutable, out-of-library engineering namespace."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'combat-por-3'))
import pobase as base
from pobase import (W,R,E,A,L,Q,U,V,B,Y,health,read,fh,now,clock,raw,sig,sha,bind,
                    os,subprocess,json,hashlib,orjson,time,gzip,Counter,defaultdict,contextlib)
D=R/'docs/combat-night-20261224'
T=L/'combat-night-20261224/run01'
HOME=T.parent
sys.path.insert(0,str(D/'handoff'))

assert __debug__ and H==E/'combat-night-20261224'
def guard(reserve=0):
    h=health()
    if h['ac']!=1 or h['ram']<3.9e9 or h['free']<71e9+reserve:
        raise RuntimeError(('resource stop',h))
    assert not read(B/'owner.json') and read(B/'status.json')['state']=='error'
    assert read(Y/'control.json')['action']=='pause' and (U/'closed.json').is_file()
    return h
def put(p,x,level=1):
    # Windows may return the extended local drive form during concurrent mkdir.
    # Normalize only that spelling, and require both the lexical and the resolved
    # destination to be identical local workspace paths. Never accept a junction.
    logical=Path(os.path.abspath(p))
    assert HOME in logical.parents or D in logical.parents,logical
    resolved=str(logical.resolve())
    if os.name=='nt' and resolved.startswith('\\\\?\\'+logical.drive+'\\'):
        resolved=resolved[4:]
    p=Path(resolved)
    assert p==logical and (HOME in p.parents or D in p.parents),(logical,p)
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


TRACE=L/'combat-trace-1/run01'
DEEP=L/'combat-deep-1/run01'
ENGINE=Q/'build/a2'
PIN='7d05b7793fb8408d6ae72a62575d90858d9c1a4573ab5b65c36f45ff9e0f51d9'
BASE='c4828298c3bdba2039f554804c4eaf3911824897'
import datetime
BEGIN=read(T/'start.json')
END=datetime.datetime.fromisoformat(BEGIN['deadline']).timestamp()
def checktime(reserve=0):
    assert time.time()+reserve<END and BEGIN['head']==BASE
    return guard()
