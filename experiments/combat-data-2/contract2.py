"""DATA-2 storage, run identity, measurements. No game imports in readers."""
import os,sys,time,shutil,hashlib,datetime,ctypes as ct,orjson,gzip,zlib,msvcrt
from pathlib import Path
from collections import Counter,defaultdict
from contextlib import closing,contextmanager
E=Path(__file__).resolve().parent
R=E.parents[1]
ROOT=R.parent
A=ROOT/'sts2-assets'
L=A/'experiment-logs'
D=L/'combat-diversity-2/main'
P=L/'combat-data-1/night'
COLD=L/'combat-frontier-11/first/build'
W=ROOT/E.name
H=L/E.name/'run01'
GB=10**9
def raw(x):return orjson.dumps(x,option=orjson.OPT_SORT_KEYS|orjson.OPT_NON_STR_KEYS|orjson.OPT_SERIALIZE_NUMPY)
def sha(x):return hashlib.sha256(x).hexdigest()
def sig(x):return sha(raw(x))
def digest(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        while (v:=f.read(1048576)):h.update(v)
    return h.hexdigest()
def read(p):
    s=p.read_bytes()
    return orjson.loads(gzip.decompress(s) if p.suffix=='.gz' else s)
def checked(ref):
    p=A/ref['path']
    assert A in p.resolve().parents and p.stat().st_size==ref['bytes']and digest(p)==ref['sha256'],p
    return p
def load(ref):return read(checked(ref))
START=read(W/'start.json')
def elapsed():return max(time.monotonic()-START['mono'],time.time()-START['t0'])
def left():return START['budget_s']-elapsed()
def stamp():
    b=(ct.c_ulonglong*8)();b[0]=64
    assert ct.windll.kernel32.GlobalMemoryStatusEx(b)
    s=(ct.c_ubyte*12)();assert ct.windll.kernel32.GetSystemPowerStatus(s)
    a=(ct.c_ulonglong*14)()
    assert ct.windll.psapi.GetPerformanceInfo(ct.byref(a),ct.sizeof(a))
    return dict(at=datetime.datetime.now().astimezone().isoformat(),elapsed=round(elapsed(),4),
        free=shutil.disk_usage(W).free,ram=b[2],commit=a[1]/a[2],ac=s[0])
def guard(extra=0,tail=1800):
    a=stamp()
    assert __debug__ and a['ac']==1 and a['free']>75*GB+extra and a['ram']>6*GB and a['commit']<.80 and left()>tail,a
    assert not (W/'closed.json').exists() and not (W/'pause').exists()
    return a
def target(p):
    assert __debug__ and not (W/'closed.json').exists() and not p.exists()
    assert any(q in p.resolve().parents and q==q.resolve()for q in [W,H]),p
    p.parent.mkdir(exist_ok=True,parents=True)
    return p
def put(p,b):
    with target(p).open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
def publish(p,x):
    b=raw(x)
    tmp=target(p).with_name(p.name+f'.{time.time_ns()}.part')
    put(tmp,gzip.compress(b,compresslevel=2,mtime=0) if p.suffix=='.gz'else b)
    tmp.rename(p)
def freeze(p,x):
    if p.exists():assert raw(read(p))==raw(x),p
    else:publish(p,x)
def alloc(p):
    info=(ct.c_int64*3)()
    with p.open('rb')as fp:
        h=ct.c_void_p(msvcrt.get_osfhandle(fp.fileno()))
        assert ct.windll.kernel32.GetFileInformationByHandleEx(h,1,ct.byref(info),24),p
        assert info[1]==os.fstat(fp.fileno()).st_size
    return info[0]
def physical(folder):
    seen=set();n=b=log=0
    for p in folder.rglob('*'):
        if not p.is_file():continue
        s=p.stat();k=(s.st_dev,s.st_ino)
        if k in seen:continue
        seen.add(k);n+=1;b+=alloc(p);log+=s.st_size
    return dict(files=n,allocated=b,logical=log)
@contextmanager
def writer():
    with (W/'writer.lock').open('a+b')as lock:
        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        try:yield
        finally:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
def cpu():
    a=(ct.c_ulonglong*12)()
    assert ct.windll.kernel32.QueryInformationJobObject(None,8,ct.byref(a),96,None)
    return (a[0]+a[1])*1e-7
if __name__=='__main__':print(stamp(),physical(W))

def private_bytes():
    b=(ct.c_ulonglong*10)()
    b[0]=ct.sizeof(b)
    assert ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1),ct.byref(b),ct.sizeof(b))
    return b[9]
