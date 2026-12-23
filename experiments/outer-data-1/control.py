"""Windows job supervision and status. Only the owned process tree enters this job."""
from foundation import *
from ctypes import wintypes as w
import importlib
def status():
 for x in ('closed','progress','pulse','control'):
  p=U/(x+'.json')
  if p.exists():print(x,read(p))
 print(health())
def pause(tag):
 assert not ARC and (U/'start.json').exists()
 put(U/'control.json',dict(at=now(),action='pause',reason=tag,request=time.time_ns()),replace=True)
def paused():
 p=U/'control.json'
 return p.exists()and read(p)['action']=='pause'
def supervise(args):
 safe();assert args[0] in ['pilot','produce','review','testbed','historical','audit','verify','archive']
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
 p=subprocess.Popen([sys.executable,'-X','utf8','-B',__file__,'child',*args],stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
 log=access(U/'meter'/f'{args[0]}-{time.time_ns()}.jsonl');log.parent.mkdir(exist_ok=True)
 def info():
  buf=ctypes.create_string_buffer(144)
  assert k.QueryInformationJobObject(job,8,buf,96,None),ctypes.get_last_error()
  def q(i):return ctypes.c_ulonglong.from_buffer(buf,i).value
  d=health();d.update(user=q(0)*1e-7,kernel=q(8)*1e-7,totalProc=w.DWORD.from_buffer(buf,36).value,active=w.DWORD.from_buffer(buf,40).value,write=q(80),leader=p.pid)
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
    if i%15==0 or done is not None:
     try:d['gpuMiB']=int(subprocess.check_output(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],timeout=5).strip())
     except Exception:d['gpuMiB']=None
    i+=1
    f.write(raw(dict(args=args,exit=done,**d))+b'\n');f.flush()
    if done is not None:return done
    if d['free']<=110e9 or d['ram']<3.9e9 or d['ac']!=1:
     if not paused():pause('resources')
    if d['free']<=101e9:raise RuntimeError('job disk emergency')
    try:p.wait(timeout=4)
    except subprocess.TimeoutExpired:pass
 finally:
  if not p.stdin.closed:p.stdin.close()
  k.CloseHandle(job);p.wait(timeout=15)
def main(cmd,*args):
 if cmd=='status':return status()
 if cmd=='pause':return pause('manual')
 if cmd=='child':
  assert sys.stdin.readline().strip()=='begin'
  with writer():
   health0=verify_pins()
   if args[0]=='produce'and args[1:]==('resume',):
    if paused():put(U/'control.json',dict(at=now(),action='resume',request=read(U/'control.json')),replace=True)
   assert not paused()
   event('start',argv=args,state=health0)
   try:importlib.import_module(args[0]).run(*args[1:])
   except BaseException:
    event('halt',argv=args,trace=traceback.format_exc());raise
   if not (U/'closed.json').exists():event('end',argv=args,state=health())
  return
 sys.exit(supervise([cmd,*args]))
if __name__=='__main__':main(*sys.argv[1:])
