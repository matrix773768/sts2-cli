from identity import *
import ctypes as ct,tempfile,threading
from ctypes import wintypes as wt
sys.path.insert(0,str(REPO/"tools"))
from training_manager import windows as win
with tempfile.TemporaryDirectory(dir=LOG) as temp:
    target=Path(temp)/"manifest.json";write(target,{"version":1})
    create=win.api("CreateFileW",wt.HANDLE,wt.LPCWSTR,wt.DWORD,wt.DWORD,ct.c_void_p,wt.DWORD,wt.DWORD,wt.HANDLE)
    handle=create(str(target),0x80000000,0,None,3,0,None)
    assert handle not in (None,ct.c_void_p(-1).value)
    start=time.time();release=threading.Timer(.35,win.close,args=(handle,));release.start()
    try:write(target,{"version":2})
    finally:release.join()
    assert read(target)=={"version":2} and time.time()-start>=.3
    write(OUT/"sharing-retry-proof.json",dict(locked_seconds=.35,elapsed=time.time()-start,atomic_replacement=True,dispatcher=read(LOG/"controller-quiet.json")))
