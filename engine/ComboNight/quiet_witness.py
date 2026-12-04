from quiet_mode import *

proc=win.current()
in_job=wt.BOOL();win.checked(win.api("IsProcessInJob",wt.BOOL,wt.HANDLE,wt.HANDLE,ct.POINTER(wt.BOOL))(proc,None,ct.byref(in_job)))
allowed=ct.c_size_t();system=ct.c_size_t()
win.checked(win.api("GetProcessAffinityMask",wt.BOOL,wt.HANDLE,ct.POINTER(ct.c_size_t),ct.POINTER(ct.c_size_t))(proc,ct.byref(allowed),ct.byref(system)))
priority=win.api("GetPriorityClass",wt.DWORD,wt.HANDLE)(proc)
eco=(wt.DWORD*3)(1,0,0)
eco_read=bool(win.api("GetProcessInformation",wt.BOOL,wt.HANDLE,ct.c_int,ct.c_void_p,wt.DWORD)(proc,4,ct.byref(eco),ct.sizeof(eco)))
registered=read(OUT/"quiet-envelope.json")
assert in_job.value and allowed.value==sum(1<<i for i in registered["processors"]) and priority==0x40
name=sys.argv[1] if len(sys.argv)>1 else "quiet-worker-witness"
write(OUT/(name+".json"),dict(epoch=time.time(),mask=allowed.value,pid=os.getpid(),in_job=bool(in_job.value),priority=priority,eco_read=eco_read,eco_runtime=list(eco)))
