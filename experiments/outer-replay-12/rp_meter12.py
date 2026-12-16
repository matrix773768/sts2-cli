"""Incremental allocation metering. Dispatch has separate synchronous guards."""
from domain12 import *
import ctypes as c
from ctypes import wintypes as w
from collections import Counter
kernel=c.WinDLL('kernel32',use_last_error=True)
create=kernel.CreateFileW
create.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
create.restype=w.HANDLE
info=kernel.GetFileInformationByHandleEx
info.argtypes=[w.HANDLE,c.c_int,c.c_void_p,w.DWORD]
kernel.CloseHandle.argtypes=[w.HANDLE]
def allocate(p):
    h=create(p,128,7,None,3,0x00200000,None)
    if h==c.c_void_p(-1).value:raise c.WinError(c.get_last_error())
    try:
        b=(c.c_int64*3)()
        if not info(h,1,c.byref(b),c.sizeof(b)):raise c.WinError(c.get_last_error())
        return b[0]
    finally:kernel.CloseHandle(h)
def measure(prev):
    current={};stats=Counter();sizes=Counter()
    def walk(d,part):
        with os.scandir(d) as files:
            for v in files:
                try:
                    st=v.stat(follow_symlinks=False)
                    assert not st.st_file_attributes&1024
                    if v.is_dir(follow_symlinks=False):
                        walk(v.path,part or v.name)
                    else:
                        tag=(st.st_size,st.st_mtime_ns)
                        key=v.path
                        old=prev.get(key)
                        n=old[1] if old and old[0]==tag else allocate(key)
                        current[key]=tag,n
                        stats.update(n=1,logical=st.st_size,allocated=n)
                        sizes[part or 'root']+=n
                except FileNotFoundError:pass
                except PermissionError:stats['busy']+=1
    walk(JOB,None)
    walk(HERE,'repository')
    return current,dict(**stats,groups=sizes)
def watch():
    dest=JOB/'meters'/f'{time.time_ns()}.jsonl'
    dest.parent.mkdir(exist_ok=True)
    prev={};last=None
    with dest.open('xb') as f:
        while now()<DRAIN-timedelta(seconds=90):
            start=time.time()
            prev,m=measure(prev)
            m.update(free=shutil.disk_usage(ASSET).free,ac=power(),at=now().isoformat(),epoch=time.time(),
                active=[p.name for p in (JOB/'tasks').iterdir() if not list(p.glob('jobs/*.json'))],scan=time.time()-start)
            if last:
                dt=max(.001,m['epoch']-last['epoch'])
                m['external_net_Bps']=round((last['free']-m['free']-(m['allocated']-last['allocated']))/dt)
            last=m
            f.write(orjson.dumps(m)+b'\n');f.flush()
            stop=90000000000 if (JOB/'fallback.json').exists() else 110000000000
            if not power() or m['free']<=stop+SAFE+EXTERNAL:
                if not (JOB/'stop.json').exists():save(JOB/'stop.json',m)
                break
            if (JOB/'stop.json').exists() or (JOB/'finish-watch.json').exists():break
            while time.time()-start<60 and not (JOB/'finish-watch.json').exists():time.sleep(2)
    print(pin(dest),last)
if __name__=='__main__':watch()
