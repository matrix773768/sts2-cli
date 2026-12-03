"""Resume the last committed generation with bounded retries for Windows atomic publication."""
import argparse
import errno
from night_inputs import *

def retry_replace(original,src,dst,*args,**kwargs):
    dest=Path(dst).resolve()
    if not any(dest.is_relative_to(base) for base in (MODEL,LOG)):return original(src,dst,*args,**kwargs)
    for attempt,delay in enumerate((.02,.04,.08,.16,.32,.64,1,1,1,1,None)):
        try:return original(src,dst,*args,**kwargs)
        except PermissionError as exc:
            if getattr(exc,"winerror",None) not in (5,32,33) or delay is None:raise
            with (LOG/"publication-retries.jsonl").open("a",encoding="utf8") as f:
                f.write(json.dumps(dict(t=time.time(),path=dest.name,attempt=attempt+1,delay=delay,code=exc.winerror))+"\n")
            time.sleep(delay)

def test():
    # Hold an actual handle without FILE_SHARE_DELETE, then release it from another thread.
    import ctypes
    import threading
    from ctypes import wintypes
    k=ctypes.WinDLL("kernel32",use_last_error=True);k.CreateFileW.restype=wintypes.HANDLE
    with tempfile.TemporaryDirectory(dir=LOG) as tmp:
        dest=Path(tmp)/"capacity.json";src=Path(tmp)/"capacity.json.writing"
        dest.write_bytes(b"old");src.write_bytes(b"new")
        h=k.CreateFileW(str(dest),0x80000000,1,None,3,0,None)
        if h in (-1,ctypes.c_void_p(-1).value,None):raise ctypes.WinError(ctypes.get_last_error())
        timer=threading.Timer(.18,lambda:k.CloseHandle(wintypes.HANDLE(h)));timer.start()
        retry_replace(os.replace,src,dest);timer.join()
        assert dest.read_bytes()==b"new" and not src.exists()
    save(LOG/"io-recovery-test.json",dict(real_windows_handle=True,publish_after_release=True))

def resume():
    from night import run
    from unittest.mock import patch
    from functools import partial
    case=read(LOG/"interruption-1767/sealed.json")
    assert (LOG/"io-recovery-test.json").exists() and case["update"]==1767
    from control import verify_sources
    verify_sources()
    with patch.object(os,"replace",partial(retry_replace,os.replace)):run("train")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("test","resume","supervise"));mode=p.parse_args().mode
    if mode=="test":test()
    elif mode=="resume":resume()
    else:
        from control import bounded
        rc=bounded([sys.executable,"-u",str(HERE/"recover_io.py"),"resume"],deadline("train_stop"),LOG/"train.log")
        save(LOG/"supervisor.json",dict(exit=rc,stopped=time.time(),resumed_from=1767))
        sys.exit(rc)
