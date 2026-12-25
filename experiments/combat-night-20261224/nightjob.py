"""Only a named POR child may enter the kill-on-close job."""
from nbase import *
import ctypes,msvcrt
import pohost,importlib
from ctypes import wintypes as w
def supervise(args):
 checktime(120);guard(1e9);assert args[0] in ('perf','nbuild','panel','rootpanel','hunter','deeper','ncheck','nchance','diag','ntrial','cold','exportpanel')
 k=ctypes.WinDLL('kernel32',use_last_error=True)
 k.CreateJobObjectW.restype=w.HANDLE
 k.AssignProcessToJobObject.argtypes=[w.HANDLE,w.HANDLE]
 k.SetInformationJobObject.argtypes=[w.HANDLE,ctypes.c_int,ctypes.c_void_p,w.DWORD]
 k.QueryInformationJobObject.argtypes=k.SetInformationJobObject.argtypes+[ctypes.c_void_p]
 k.CloseHandle.argtypes=[w.HANDLE]
 job=k.CreateJobObjectW(None,None)
 assert job and ctypes.sizeof(ctypes.c_void_p)==8
 flags=ctypes.create_string_buffer(144);w.DWORD.from_buffer(flags,16).value=0x2000
 assert k.SetInformationJobObject(job,9,ctypes.byref(flags),144),ctypes.get_last_error()
 p=subprocess.Popen([sys.executable,'-u','-X','utf8','-B',__file__,'child',*args],stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
 log=(HOME/'meter'/f'{args[0]}-{time.time_ns()}.jsonl');log.parent.mkdir(exist_ok=True,parents=True)
 def info():
  buf=ctypes.create_string_buffer(144)
  assert k.QueryInformationJobObject(job,8,buf,96,None),ctypes.get_last_error()
  def q(i):return ctypes.c_ulonglong.from_buffer(buf,i).value
  d=health();d.update(**pohost.meters());d.update(user=q(0)*1e-7,kernel=q(8)*1e-7,totalProc=w.DWORD.from_buffer(buf,36).value,active=w.DWORD.from_buffer(buf,40).value,ioread=q(72),write=q(80),leader=p.pid)
  assert k.QueryInformationJobObject(job,9,buf,144,None),ctypes.get_last_error()
  d['jobPeakCommit']=q(136)
  return d
 try:
  assert k.AssignProcessToJobObject(job,w.HANDLE(p._handle)),ctypes.get_last_error()
  with log.open('xb')as f:
   p.stdin.write(b'begin\n');p.stdin.close()
   i=0
   while True:
    d=info();done=p.poll()
    i+=1
    f.write(raw(dict(args=args,exit=done,**d))+b'\n');f.flush()
    if done is not None:
     for _ in range(80):
      if not info()['active']:break
      time.sleep(.125)
     end=info()
     f.write(raw(dict(args=args,exit=done,drained=True,**end))+b'\n')
     assert end['active']==0
     return done
    if time.time()>END-120 or d['free']<=70.8e9 or d['ram']<3.9e9 or d['ac']!=1:
     if not (HOME/'stop.json').exists():put(HOME/'stop.json',d)
    if time.time()>=END-45 or d['free']<=70.1e9:raise RuntimeError('job disk emergency')
    try:p.wait(timeout=1.5)
    except subprocess.TimeoutExpired:pass
 finally:
  if not p.stdin.closed:p.stdin.close()
  k.CloseHandle(job);p.wait(timeout=15)


def accounting():
    # The supervisor owns the job. NULL selects the current (innermost) job.
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    buf=ctypes.create_string_buffer(96)
    assert k.QueryInformationJobObject(None,8,ctypes.byref(buf),96,None)
    return sum(ctypes.c_ulonglong.from_buffer(buf,i).value for i in [0,8])*1e-7
if __name__=='__main__':
    if sys.argv[1]!='child':sys.exit(supervise(sys.argv[1:]))
    assert sys.stdin.readline().strip()=='begin'
    with (HOME/'exclusive.lock').open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        assert not (HOME/'stop.json').exists()
        try:importlib.import_module(sys.argv[2]).run(*sys.argv[3:])
        except BaseException:
            import traceback
            put(HOME/'failures'/f'{time.time_ns()}.txt',str(sys.argv)+'\n'+traceback.format_exc())
            raise
        finally:
            import multiprocessing.util
            multiprocessing.util._run_finalizers()
