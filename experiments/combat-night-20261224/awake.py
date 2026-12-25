"""A lifetime-scoped worker request only while active on AC. No display/power plan changes."""
from nbase import *
import ctypes
def run():
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.SetThreadExecutionState.restype=ctypes.c_uint
    user=HOME/'let-sleep'
    f=HOME/'power'/f'{os.getpid()}.jsonl';f.parent.mkdir(exist_ok=True)
    with f.open('xb') as out:
        try:
            assert k.SetThreadExecutionState(ctypes.c_uint(0x80000001))
            out.write(raw(dict(when=now(),pid=os.getpid(),ac=guard()['ac'],mode='active on AC; display unchanged'))+b'\n')
            out.flush();print('awake',now(),os.getpid(),flush=True)
            while time.time()<END-250 and not user.exists() and not (HOME/'stop.json').exists() and not (T/'closed.json').exists():
                if health()['ac']!=1:break
                time.sleep(12)
        finally:
            assert k.SetThreadExecutionState(ctypes.c_uint(0x80000000))
            out.write(raw(dict(when=now(),pid=os.getpid(),mode='released'))+b'\n')
    print('released',now())
if __name__=='__main__':run()
